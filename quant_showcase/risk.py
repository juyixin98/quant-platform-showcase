from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal

from .models import OrderIntent, PortfolioSnapshot, Side


@dataclass(frozen=True)
class RiskLimits:
    max_order_notional: Decimal
    allowed_symbols: frozenset[str]

    def __post_init__(self) -> None:
        if (
            not self.max_order_notional.is_finite()
            or self.max_order_notional <= Decimal("0")
        ):
            raise ValueError("max_order_notional must be positive and finite")


@dataclass(frozen=True)
class RiskDecision:
    accepted: bool
    code: str


class RiskGate:
    def __init__(self, limits: RiskLimits) -> None:
        self._limits = limits

    def evaluate(
        self, intent: OrderIntent, portfolio: PortfolioSnapshot
    ) -> RiskDecision:
        if intent.symbol not in self._limits.allowed_symbols:
            return RiskDecision(False, "SYMBOL_NOT_ALLOWED")
        if intent.notional > self._limits.max_order_notional:
            return RiskDecision(False, "MAX_ORDER_NOTIONAL")
        if intent.side is Side.BUY and intent.notional > portfolio.available_cash:
            return RiskDecision(False, "INSUFFICIENT_CASH")
        if intent.side is Side.SELL:
            position = portfolio.positions.get(intent.symbol, Decimal("0"))
            if intent.quantity > position:
                return RiskDecision(False, "INSUFFICIENT_POSITION")
        return RiskDecision(True, "ACCEPTED")
