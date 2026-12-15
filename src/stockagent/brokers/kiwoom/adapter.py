from __future__ import annotations

from ..base import Quote
from .client import KiwoomClient
from .parse import to_float, to_int


class KiwoomAdapter:
    """BrokerAdapter implementation on Kiwoom ka10001 (basic stock info).

    Field names below are the ones I expect from ka10001; stk_cd, stk_nm and cur_prc are
    confirmed by third-party docs, the rest must be checked against the raw response
    (every raw response is stored, so a wrong mapping can be fixed and re-parsed later).
    """

    def __init__(self, client: KiwoomClient):
        self._client = client

    def get_quote(self, stock_code: str) -> Quote:
        raw = self._client.call("/api/dostk/stkinfo", "ka10001", {"stk_cd": stock_code})
        return Quote(
            stock_code=stock_code,
            stock_name=raw.get("stk_nm"),
            price=to_int(raw.get("cur_prc"), absolute=True),  # sign = direction vs prev close
            change_amount=to_int(raw.get("pred_pre")),
            change_rate=to_float(raw.get("flu_rt")),
            volume=to_int(raw.get("trde_qty"), absolute=True),
            per=to_float(raw.get("per")),
            pbr=to_float(raw.get("pbr")),
            raw=raw,
        )
