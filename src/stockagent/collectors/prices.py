from __future__ import annotations

import logging
from dataclasses import dataclass, field

from ..brokers.base import BrokerAdapter
from ..db import Repository

log = logging.getLogger(__name__)


@dataclass
class CollectResult:
    ok: list[str] = field(default_factory=list)
    failed: dict[str, str] = field(default_factory=dict)


def collect_prices(adapter: BrokerAdapter, repo: Repository, codes: list[str] | None = None) -> CollectResult:
    """Fetch a quote for each watchlist stock. One failure never stops the others."""
    result = CollectResult()
    for code in codes if codes is not None else repo.list_watch():
        try:
            repo.save_quote(adapter.get_quote(code))
            result.ok.append(code)
        except Exception as exc:  # noqa: BLE001 - record and continue
            log.error("collect failed for %s: %s", code, exc)
            result.failed[code] = str(exc)
    return result
