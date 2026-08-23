from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from typing import Any


def _canonical_payload(payload: dict[str, Any]) -> str:
    return json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=True)


def _event_hash(
    sequence: int,
    previous_hash: str,
    event_type: str,
    actor: str,
    payload: dict[str, Any],
) -> str:
    material = "|".join(
        [str(sequence), previous_hash, event_type, actor, _canonical_payload(payload)]
    )
    return hashlib.sha256(material.encode("utf-8")).hexdigest()


@dataclass(frozen=True)
class AuditEvent:
    sequence: int
    previous_hash: str
    event_type: str
    actor: str
    payload: dict[str, Any]
    event_hash: str


class AuditTrail:
    GENESIS_HASH = "0" * 64

    def __init__(self) -> None:
        self._events: list[AuditEvent] = []

    @property
    def events(self) -> tuple[AuditEvent, ...]:
        return tuple(self._events)

    def append(
        self, event_type: str, actor: str, payload: dict[str, Any]
    ) -> AuditEvent:
        sequence = len(self._events) + 1
        previous_hash = (
            self._events[-1].event_hash if self._events else self.GENESIS_HASH
        )
        event = AuditEvent(
            sequence=sequence,
            previous_hash=previous_hash,
            event_type=event_type,
            actor=actor,
            payload=dict(payload),
            event_hash=_event_hash(sequence, previous_hash, event_type, actor, payload),
        )
        self._events.append(event)
        return event

    def verify(self) -> bool:
        previous_hash = self.GENESIS_HASH
        for expected_sequence, event in enumerate(self._events, start=1):
            if (
                event.sequence != expected_sequence
                or event.previous_hash != previous_hash
            ):
                return False
            expected_hash = _event_hash(
                event.sequence,
                event.previous_hash,
                event.event_type,
                event.actor,
                event.payload,
            )
            if event.event_hash != expected_hash:
                return False
            previous_hash = event.event_hash
        return True
