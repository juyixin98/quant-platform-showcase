from decimal import Decimal
from unittest import TestCase

from quant_showcase.audit import AuditTrail
from quant_showcase.models import OrderIntent, OrderState, PortfolioSnapshot, Side
from quant_showcase.oms import OrderManagementSystem, RecordingGateway, SubmitOutcome
from quant_showcase.risk import RiskGate, RiskLimits


class OmsTests(TestCase):
    def setUp(self) -> None:
        self.gateway = RecordingGateway()
        self.audit = AuditTrail()
        core = RiskGate(RiskLimits(Decimal("1000"), frozenset({"BTC-USDT"})))
        hard = RiskGate(RiskLimits(Decimal("750"), frozenset({"BTC-USDT"})))
        self.oms = OrderManagementSystem(core, hard, self.gateway, self.audit)
        self.portfolio = PortfolioSnapshot(Decimal("5000"), {"BTC-USDT": Decimal("1")})

    def intent(
        self,
        order_id: str = "order-one",
        quantity: str = "0.01",
        price: str = "50000",
    ) -> OrderIntent:
        return OrderIntent(
            order_id,
            "account-one",
            "BTC-USDT",
            Side.BUY,
            Decimal(quantity),
            Decimal(price),
        )

    def test_accepts_and_forwards_once(self) -> None:
        result = self.oms.submit(self.intent(), self.portfolio)
        self.assertEqual(result.outcome, SubmitOutcome.SUBMITTED)
        self.assertEqual(len(self.gateway.submitted), 1)

    def test_rejection_never_reaches_gateway(self) -> None:
        result = self.oms.submit(self.intent(quantity="0.02"), self.portfolio)
        self.assertEqual(result.code, "GATEWAY_MAX_ORDER_NOTIONAL")
        self.assertEqual(self.gateway.submitted, [])

    def test_identical_retry_is_idempotent(self) -> None:
        intent = self.intent()
        self.oms.submit(intent, self.portfolio)
        replay = self.oms.submit(intent, self.portfolio)
        self.assertEqual(replay.outcome, SubmitOutcome.IDEMPOTENT_REPLAY)
        self.assertEqual(len(self.gateway.submitted), 1)

    def test_changed_retry_is_conflict(self) -> None:
        self.oms.submit(self.intent(), self.portfolio)
        conflict = self.oms.submit(self.intent(quantity="0.011"), self.portfolio)
        self.assertEqual(conflict.outcome, SubmitOutcome.IDEMPOTENCY_CONFLICT)
        self.assertEqual(len(self.gateway.submitted), 1)

    def test_gateway_failure_can_be_retried(self) -> None:
        self.gateway.fail_next = True
        failed = self.oms.submit(self.intent(), self.portfolio)
        retried = self.oms.submit(self.intent(), self.portfolio)
        self.assertEqual(failed.outcome, SubmitOutcome.GATEWAY_FAILED)
        self.assertEqual(retried.outcome, SubmitOutcome.SUBMITTED)

    def test_partial_then_complete_fill(self) -> None:
        self.oms.submit(self.intent(), self.portfolio)
        partial = self.oms.transition(
            "order-one", OrderState.PARTIALLY_FILLED, Decimal("0.004")
        )
        self.assertEqual(partial.filled_quantity, Decimal("0.004"))
        complete = self.oms.transition("order-one", OrderState.FILLED, Decimal("0.006"))
        self.assertEqual(complete.state, OrderState.FILLED)

    def test_terminal_order_cannot_transition(self) -> None:
        self.oms.submit(self.intent(), self.portfolio)
        self.oms.transition("order-one", OrderState.CANCELED)
        with self.assertRaisesRegex(ValueError, "invalid transition"):
            self.oms.transition(
                "order-one", OrderState.PARTIALLY_FILLED, Decimal("0.001")
            )
