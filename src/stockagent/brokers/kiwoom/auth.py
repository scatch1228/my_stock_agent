from __future__ import annotations

import hashlib
import json
import os
from datetime import datetime, timedelta
from pathlib import Path
from typing import Callable
from zoneinfo import ZoneInfo

import requests

KST = ZoneInfo("Asia/Seoul")
REFRESH_MARGIN = timedelta(seconds=120)
JSON_HEADER = "application/json;charset=UTF-8"


def parse_expires_dt(value: str) -> datetime:
    """expires_dt looks like '20241107083713' (assumed KST; verify against the official guide)."""
    return datetime.strptime(value, "%Y%m%d%H%M%S").replace(tzinfo=KST)


class TokenManager:
    """Issues (au10001) and caches the access token, refreshing shortly before expiry."""

    def __init__(
        self,
        host: str,
        app_key: str,
        app_secret: str,
        cache_path: Path,
        session: requests.Session | None = None,
        clock: Callable[[], datetime] | None = None,
    ):
        self.host = host
        self._app_key = app_key
        self._app_secret = app_secret
        self._cache_path = Path(cache_path)
        self._session = session or requests.Session()
        self._clock = clock or (lambda: datetime.now(KST))
        self._key_id = hashlib.sha256(app_key.encode()).hexdigest()[:12]
        self._token: str | None = None
        self._expires: datetime | None = None

    def get_token(self) -> str:
        if self._is_valid():
            return self._token  # type: ignore[return-value]
        self._load_cache()
        if self._is_valid():
            return self._token  # type: ignore[return-value]
        self._issue()
        return self._token  # type: ignore[return-value]

    def invalidate(self) -> None:
        self._token = None
        self._expires = None
        self._cache_path.unlink(missing_ok=True)

    def _is_valid(self) -> bool:
        return bool(self._token and self._expires and self._clock() < self._expires - REFRESH_MARGIN)

    def _issue(self) -> None:
        resp = self._session.post(
            f"{self.host}/oauth2/token",
            json={
                "grant_type": "client_credentials",
                "appkey": self._app_key,
                "secretkey": self._app_secret,
            },
            headers={"Content-Type": JSON_HEADER},
            timeout=10,
        )
        resp.raise_for_status()
        body = resp.json()
        if body.get("return_code") != 0:
            raise RuntimeError(f"Token issuance failed: {body.get('return_msg')}")
        self._token = body["token"]
        self._expires = parse_expires_dt(body["expires_dt"])
        self._save_cache(body["expires_dt"])

    def _load_cache(self) -> None:
        try:
            data = json.loads(self._cache_path.read_text())
            if data.get("host") != self.host or data.get("key_id") != self._key_id:
                return
            self._token = data["token"]
            self._expires = parse_expires_dt(data["expires_dt"])
        except (FileNotFoundError, KeyError, ValueError, json.JSONDecodeError):
            self._token = None
            self._expires = None

    def _save_cache(self, expires_dt: str) -> None:
        self._cache_path.parent.mkdir(parents=True, exist_ok=True)
        payload = json.dumps(
            {"host": self.host, "key_id": self._key_id, "token": self._token, "expires_dt": expires_dt}
        )
        fd = os.open(self._cache_path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(fd, "w") as f:
            f.write(payload)
