from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any

_SENSITIVE_KEYS = {
    "apikey",
    "authorization",
    "cookie",
    "mnemonic",
    "password",
    "privatekey",
    "secret",
    "seedphrase",
    "token",
}
_REDACTED = "[REDACTED]"


def _normalized_key(key: str) -> str:
    return key.replace("_", "").replace("-", "").lower()


def redact(value: Any) -> Any:
    if isinstance(value, Mapping):
        return {
            key: (
                _REDACTED
                if _normalized_key(str(key)) in _SENSITIVE_KEYS
                else redact(item)
            )
            for key, item in value.items()
        }
    if isinstance(value, Sequence) and not isinstance(value, (str, bytes, bytearray)):
        return [redact(item) for item in value]
    return value
