from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from decimal import Decimal
from enum import Enum
from typing import Protocol

from .audit import AuditTrail
from .models import Order, OrderIntent, OrderState, PortfolioSnapshot
from .risk import RiskGate


class SubmitOutcome(str, Enum):
    SUBMITTED = "SUBMITTED"
    REJECTED = "REJECTED"
    IDEMPOTENT_REPLAY = "IDEMPOTENT_REPLAY"
    IDEMPOTENCY_CONFLICT = "IDEMPOTENCY_CONFLICT"
    GATEWAY_FAILED = "GATEWAY_FAILED"


@dataclass(frozen=True)
class SubmitResult:
    outcome: SubmitOutcome
    code: str
    order: Order | None


class Gateway(Protocol):
    def submit(self, intent: OrderIntent) -> None: ...


class RecordingGateway:
    def __init__(self) -> None:
        self.submitted: list[OrderIntent] = []
        self.fail_next = False

    def submit(self, intent: OrderIntent) -> None:
        if self.fail_next:
            self.fail_next = False
            raise RuntimeError("synthetic gateway outage")
        self.submitted.append(intent)


_ALLOWED_TRANSITIONS: dict[OrderState, frozenset[OrderState]] = {
    OrderState.SUBMITTED: frozenset(
        {OrderState.PARTIALLY_FILLED, OrderState.FILLED, OrderState.CANCELED}
    ),
    OrderState.PARTIALLY_FILLED: frozenset(
        {OrderState.PARTIALLY_FILLED, OrderState.FILLED, OrderState.CANCELED}
    ),
    OrderState.FILLED: frozenset(),
    OrderState.CANCELED: frozenset(),
    OrderState.REJECTED: frozenset(),
}


def _intent_fingerprint(intent: OrderIntent) -> str:
    encoded = json.dumps(
        intent.canonical_fields(), sort_keys=True, separators=(",", ":")
    )
    return hashlib.sha256(encoded.encode("utf-8")).hexdigest()


class OrderManagementSystem:
    def __init__(
        self,
        core_risk: RiskGate,
        gateway_risk: RiskGate,
        gateway: Gateway,
        audit: AuditTrail,
    ) -> None:
        self._core_risk = core_risk
        self._gateway_risk = gateway_risk
        self._gateway = gateway
        self._audit = audit
        self._fingerprints: dict[str, str] = {}
        self._results: dict[str, SubmitResult] = {}
        self._orders: dict[str, Order] = {}

    def submit(self, intent: OrderIntent, portfolio: PortfolioSnapshot) -> SubmitResult:
        fingerprint = _intent_fingerprint(intent)
        existing_fingerprint = self._fingerprints.get(intent.client_order_id)
        if existing_fingerprint is not None:
            if existing_fingerprint != fingerprint:
                return SubmitResult(
                    SubmitOutcome.IDEMPOTENCY_CONFLICT,
                    "IDEMPOTENCY_CONFLICT",
                    None,
                )
            stored = self._results[intent.client_order_id]
            return SubmitResult(
                SubmitOutcome.IDEMPOTENT_REPLAY, stored.code, stored.order
            )

        core_decision = self._core_risk.evaluate(intent, portfolio)
        if not core_decision.accepted:
            return self._store_rejection(
                intent, fingerprint, f"CORE_{core_decision.code}"
            )

        gateway_decision = self._gateway_risk.evaluate(intent, portfolio)
        if not gateway_decision.accepted:
            return self._store_rejection(
                intent, fingerprint, f"GATEWAY_{gateway_decision.code}"
            )

        try:
            self._gateway.submit(intent)
        except Exception as exc:
            self._audit.append(
                "GATEWAY_FAILED",
                "oms",
                {
                    "client_order_id": intent.client_order_id,
                    "error_type": type(exc).__name__,
                },
            )
            return SubmitResult(SubmitOutcome.GATEWAY_FAILED, "GATEWAY_FAILED", None)

        order = Order(intent=intent, state=OrderState.SUBMITTED)
        result = SubmitResult(SubmitOutcome.SUBMITTED, "ACCEPTED", order)
        self._orders[intent.client_order_id] = order
        self._fingerprints[intent.client_order_id] = fingerprint
        self._results[intent.client_order_id] = result
        self._audit.append(
            "ORDER_SUBMITTED",
            "oms",
            {"client_order_id": intent.client_order_id, "symbol": intent.symbol},
        )
        return result

    def transition(
        self,
        client_order_id: str,
        target: OrderState,
        fill_delta: Decimal = Decimal("0"),
    ) -> Order:
        order = self._orders[client_order_id]
        if target not in _ALLOWED_TRANSITIONS[order.state]:
            raise ValueError(
                f"invalid transition {order.state.value} -> {target.value}"
            )

        next_filled = order.filled_quantity
        if target in {OrderState.PARTIALLY_FILLED, OrderState.FILLED}:
            if not fill_delta.is_finite() or fill_delta <= Decimal("0"):
                raise ValueError("fill_delta must be positive and finite")
            next_filled += fill_delta
            if next_filled > order.intent.quantity:
                raise ValueError("filled quantity exceeds requested quantity")
            if target is OrderState.FILLED and next_filled != order.intent.quantity:
                raise ValueError("FILLED requires the complete requested quantity")

        order.state = target
        order.filled_quantity = next_filled
        self._audit.append(
            "ORDER_STATE_CHANGED",
            "oms",
            {
                "client_order_id": client_order_id,
                "filled_quantity": format(next_filled, "f"),
                "state": target.value,
            },
        )
        return order

    def _store_rejection(
        self, intent: OrderIntent, fingerprint: str, code: str
    ) -> SubmitResult:
        order = Order(intent=intent, state=OrderState.REJECTED)
        result = SubmitResult(SubmitOutcome.REJECTED, code, order)
        self._fingerprints[intent.client_order_id] = fingerprint
        self._results[intent.client_order_id] = result
        self._audit.append(
            "ORDER_REJECTED",
            "risk",
            {"client_order_id": intent.client_order_id, "code": code},
        )
        return result
