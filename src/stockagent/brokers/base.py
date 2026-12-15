from __future__ import annotations

from dataclasses import dataclass, field
from typing import Protocol


@dataclass(frozen=True)
class Quote:
    stock_code: str
    stock_name: str | None
    price: int | None
    change_amount: int | None
    change_rate: float | None
    volume: int | None
    per: float | None
    pbr: float | None
    raw: dict = field(default_factory=dict, repr=False)


class BrokerAdapter(Protocol):
    """Common interface so the agent core never depends on one broker."""

    def get_quote(self, stock_code: str) -> Quote: ...
