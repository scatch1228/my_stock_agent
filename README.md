# stockagent (stage 1: collector)

Read-only Kiwoom REST API collector. No order endpoints exist in this code on purpose.

## Setup
    python -m venv .venv && source .venv/bin/activate
    pip install -r requirements.txt
    cp .env.example .env      # fill in KIWOOM_APP_KEY / KIWOOM_APP_SECRET

## Use
    python -m stockagent.cli add 005930
    python -m stockagent.cli add 000660
    python -m stockagent.cli list
    python -m stockagent.cli collect
    python -m stockagent.cli latest

## Test (offline)
    python -m pytest -q

## Layout
    stockagent/brokers/base.py            Quote + BrokerAdapter interface
    stockagent/brokers/kiwoom/auth.py     token issue + cache + early refresh
    stockagent/brokers/kiwoom/client.py   POST client (spacing, 429 backoff, return_code check)
    stockagent/brokers/kiwoom/adapter.py  ka10001 -> Quote
    stockagent/db.py                      SQLite: watchlist, quotes (raw JSON kept)
    stockagent/collectors/prices.py       watchlist -> quotes table
