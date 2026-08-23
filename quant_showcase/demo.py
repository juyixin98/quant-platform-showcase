from __future__ import annotations

from decimal import Decimal

from .audit import AuditTrail
from .models import OrderIntent, PortfolioSnapshot, Side
from .oms import OrderManagementSystem, RecordingGateway
from .risk import RiskGate, RiskLimits


def main() -> None:
    portfolio = PortfolioSnapshot(Decimal("5000"), {"BTC-USDT": Decimal("0.25")})
    core_gate = RiskGate(RiskLimits(Decimal("1000"), frozenset({"BTC-USDT"})))
    hard_gate = RiskGate(RiskLimits(Decimal("750"), frozenset({"BTC-USDT"})))
    gateway = RecordingGateway()
    audit = AuditTrail()
    oms = OrderManagementSystem(core_gate, hard_gate, gateway, audit)

    accepted = OrderIntent(
        "order-one",
        "account-demo",
        "BTC-USDT",
        Side.BUY,
        Decimal("0.01"),
        Decimal("50000"),
    )
    rejected = OrderIntent(
        "order-two",
        "account-demo",
        "BTC-USDT",
        Side.BUY,
        Decimal("0.02"),
        Decimal("50000"),
    )

    first = oms.submit(accepted, portfolio)
    replay = oms.submit(accepted, portfolio)
    blocked = oms.submit(rejected, portfolio)

    print(
        {
            "first": first.outcome.value,
            "replay": replay.outcome.value,
            "blocked": blocked.code,
            "gateway_submissions": len(gateway.submitted),
            "audit_chain_valid": audit.verify(),
        }
    )


if __name__ == "__main__":
    main()
