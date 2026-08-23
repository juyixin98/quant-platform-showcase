from decimal import Decimal
from unittest import TestCase

from quant_showcase.models import OrderIntent, PortfolioSnapshot, Side
from quant_showcase.risk import RiskGate, RiskLimits


class RiskGateTests(TestCase):
    def setUp(self) -> None:
        self.gate = RiskGate(RiskLimits(Decimal("1000"), frozenset({"BTC-USDT"})))
        self.portfolio = PortfolioSnapshot(
            Decimal("5000"), {"BTC-USDT": Decimal("0.5")}
        )

    def intent(
        self,
        side: Side = Side.BUY,
        quantity: str = "0.01",
        price: str = "50000",
        symbol: str = "BTC-USDT",
    ) -> OrderIntent:
        return OrderIntent(
            "order-one",
            "account-one",
            symbol,
            side,
            Decimal(quantity),
            Decimal(price),
        )

    def test_accepts_intent_within_limits(self) -> None:
        self.assertTrue(self.gate.evaluate(self.intent(), self.portfolio).accepted)

    def test_rejects_excess_notional(self) -> None:
        decision = self.gate.evaluate(self.intent(quantity="0.03"), self.portfolio)
        self.assertEqual(decision.code, "MAX_ORDER_NOTIONAL")

    def test_rejects_unapproved_symbol(self) -> None:
        decision = self.gate.evaluate(self.intent(symbol="ETH-USDT"), self.portfolio)
        self.assertEqual(decision.code, "SYMBOL_NOT_ALLOWED")

    def test_rejects_sell_above_position(self) -> None:
        decision = self.gate.evaluate(
            self.intent(side=Side.SELL, quantity="0.6", price="1000"), self.portfolio
        )
        self.assertEqual(decision.code, "INSUFFICIENT_POSITION")
