from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent


@dataclass(frozen=True)
class Settings:
    app_key: str
    app_secret: str
    host: str
    min_interval: float
    db_path: Path
    token_cache_path: Path


def load_settings() -> Settings:
    load_dotenv(ROOT / ".env")
    missing = [k for k in ("KIWOOM_APP_KEY", "KIWOOM_APP_SECRET") if not os.getenv(k)]
    if missing:
        raise RuntimeError(f"Missing environment variables: {', '.join(missing)} (see .env.example)")
    data_dir = ROOT / "data"
    return Settings(
        app_key=os.environ["KIWOOM_APP_KEY"],
        app_secret=os.environ["KIWOOM_APP_SECRET"],
        host=os.getenv("KIWOOM_HOST", "https://mockapi.kiwoom.com").rstrip("/"),
        min_interval=float(os.getenv("KIWOOM_MIN_INTERVAL", "0.5")),
        db_path=data_dir / "stockagent.db",
        token_cache_path=data_dir / ".token_cache.json",
    )
