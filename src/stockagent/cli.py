from __future__ import annotations

import argparse
import logging

from .brokers.kiwoom.adapter import KiwoomAdapter
from .brokers.kiwoom.auth import TokenManager
from .brokers.kiwoom.client import KiwoomClient
from .collectors.prices import collect_prices
from .config import load_settings
from .db import Repository


def build_adapter(settings) -> KiwoomAdapter:
    tokens = TokenManager(settings.host, settings.app_key, settings.app_secret, settings.token_cache_path)
    return KiwoomAdapter(KiwoomClient(settings.host, tokens, min_interval=settings.min_interval))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="stockagent")
    sub = parser.add_subparsers(dest="cmd", required=True)
    for name in ("add", "remove"):
        p = sub.add_parser(name, help=f"{name} a stock code on the watchlist")
        p.add_argument("code")
    sub.add_parser("list", help="show the watchlist")
    sub.add_parser("collect", help="fetch quotes for the watchlist")
    sub.add_parser("latest", help="show the latest stored quotes")
    args = parser.parse_args(argv)

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    settings = load_settings()
    repo = Repository(settings.db_path)
    try:
        if args.cmd == "add":
            repo.add_watch(args.code.upper())
        elif args.cmd == "remove":
            repo.remove_watch(args.code.upper())
        elif args.cmd == "list":
            print("\n".join(repo.list_watch()) or "(empty)")
        elif args.cmd == "collect":
            res = collect_prices(build_adapter(settings), repo)
            print(f"ok: {len(res.ok)}  failed: {len(res.failed)}")
            for code, msg in res.failed.items():
                print(f"  {code}: {msg}")
            return 1 if res.failed else 0
        elif args.cmd == "latest":
            for r in repo.latest_quotes():
                print(f"{r['stock_code']} {r['stock_name'] or '-':<12} price={r['price']} "
                      f"chg={r['change_amount']} ({r['change_rate']}%) vol={r['volume']} "
                      f"PER={r['per']} PBR={r['pbr']}  @{r['fetched_at']}")
    finally:
        repo.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
