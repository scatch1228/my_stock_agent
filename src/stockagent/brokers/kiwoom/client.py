from __future__ import annotations

import logging
import time

import requests

from .auth import JSON_HEADER, TokenManager

log = logging.getLogger(__name__)


class KiwoomAPIError(RuntimeError):
    def __init__(self, message: str, return_code=None):
        super().__init__(message)
        self.return_code = return_code


class KiwoomClient:
    """Thin POST client: auth header, spacing between calls, 429 backoff, return_code check."""

    def __init__(
        self,
        host: str,
        tokens: TokenManager,
        min_interval: float = 0.5,
        max_retries: int = 3,
        session: requests.Session | None = None,
    ):
        self.host = host
        self._tokens = tokens
        self._min_interval = min_interval
        self._max_retries = max_retries
        self._session = session or requests.Session()
        self._last_call = 0.0

    def _wait(self) -> None:
        gap = time.monotonic() - self._last_call
        if gap < self._min_interval:
            time.sleep(self._min_interval - gap)
        self._last_call = time.monotonic()

    def call(self, path: str, api_id: str, body: dict) -> dict:
        refreshed = False
        for attempt in range(self._max_retries + 1):
            self._wait()
            resp = self._session.post(
                f"{self.host}{path}",
                json=body,
                headers={
                    "Content-Type": JSON_HEADER,
                    "api-id": api_id,
                    "authorization": f"Bearer {self._tokens.get_token()}",
                },
                timeout=10,
            )
            if resp.status_code == 429 and attempt < self._max_retries:
                delay = 2**attempt
                log.warning("429 from %s, retrying in %ss", api_id, delay)
                time.sleep(delay)
                continue
            if resp.status_code == 401 and not refreshed:
                refreshed = True
                self._tokens.invalidate()
                continue
            resp.raise_for_status()
            data = resp.json()
            # Failures can arrive as HTTP 200 with a non-zero return_code.
            if data.get("return_code") != 0:
                raise KiwoomAPIError(
                    f"{api_id} failed: {data.get('return_msg')}", data.get("return_code")
                )
            return data
        raise KiwoomAPIError(f"{api_id}: retries exhausted")
