from __future__ import annotations

import re
from dataclasses import dataclass
from decimal import Decimal
from enum import Enum

_ID_PATTERN = re.compile(r"^[a-z][a-z0-9-]{2,63}$")
_SYMBOL_PATTERN = re.compile(r"^[A-Z0-9]{2,16}-[A-Z0-9]{2,16}$")


class Side(str, Enum):
    BUY = "BUY"
    SELL = "SELL"


class OrderState(str, Enum):
    SUBMITTED = "SUBMITTED"
    PARTIALLY_FILLED = "PARTIALLY_FILLED"
    FILLED = "FILLED"
    CANCELED = "CANCELED"
    REJECTED = "REJECTED"


def _require_identifier(label: str, value: str) -> None:
    if not _ID_PATTERN.fullmatch(value):
        raise ValueError(f"invalid {label}")


def _require_positive_decimal(label: str, value: Decimal) -> None:
    if not value.is_finite() or value <= Decimal("0"):
        raise ValueError(f"{label} must be a positive finite Decimal")


@dataclass(frozen=True)
class OrderIntent:
    client_order_id: str
    account_id: str
    symbol: str
    side: Side
    quantity: Decimal
    limit_price: Decimal

    def __post_init__(self) -> None:
        _require_identifier("client_order_id", self.client_order_id)
        _require_identifier("account_id", self.account_id)
        if not _SYMBOL_PATTERN.fullmatch(self.symbol):
            raise ValueError("invalid symbol")
        _require_positive_decimal("quantity", self.quantity)
        _require_positive_decimal("limit_price", self.limit_price)

    @property
    def notional(self) -> Decimal:
        return self.quantity * self.limit_price

    def canonical_fields(self) -> dict[str, str]:
        return {
            "account_id": self.account_id,
            "client_order_id": self.client_order_id,
            "limit_price": format(self.limit_price, "f"),
            "quantity": format(self.quantity, "f"),
            "side": self.side.value,
            "symbol": self.symbol,
        }


@dataclass(frozen=True)
class PortfolioSnapshot:
    available_cash: Decimal
    positions: dict[str, Decimal]

    def __post_init__(self) -> None:
        if not self.available_cash.is_finite() or self.available_cash < Decimal("0"):
            raise ValueError("available_cash must be a non-negative finite Decimal")
        for symbol, quantity in self.positions.items():
            if not _SYMBOL_PATTERN.fullmatch(symbol):
                raise ValueError("invalid position symbol")
            if not quantity.is_finite() or quantity < Decimal("0"):
                raise ValueError("position quantity must be non-negative and finite")


@dataclass
class Order:
    intent: OrderIntent
    state: OrderState
    filled_quantity: Decimal = Decimal("0")
