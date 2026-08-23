from dataclasses import replace
from unittest import TestCase

from quant_showcase.audit import AuditTrail
from quant_showcase.redaction import redact


class AuditAndRedactionTests(TestCase):
    def test_hash_chain_verifies(self) -> None:
        trail = AuditTrail()
        trail.append("ORDER_REJECTED", "risk", {"code": "LIMIT"})
        trail.append("ORDER_SUBMITTED", "oms", {"client_order_id": "order-one"})
        self.assertTrue(trail.verify())

    def test_tampered_payload_breaks_verification(self) -> None:
        trail = AuditTrail()
        trail.append("ORDER_REJECTED", "risk", {"code": "LIMIT"})
        original = trail._events[0]
        trail._events[0] = replace(original, payload={"code": "ACCEPTED"})
        self.assertFalse(trail.verify())

    def test_recursive_redaction(self) -> None:
        value = {
            "authorization": "synthetic-token",
            "nested": [{"private_key": "synthetic-key", "safe": "visible"}],
        }
        self.assertEqual(
            redact(value),
            {
                "authorization": "[REDACTED]",
                "nested": [{"private_key": "[REDACTED]", "safe": "visible"}],
            },
        )
