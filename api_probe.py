"""Quick probe of the Travelpayouts / Aviasales Data API.

Fetches the cheapest cached round-trip tickets from BUD for one month and
prints them to the console. No filtering, no state, no notifications yet.

Usage:
    python api_probe.py                 # next calendar month, HUF
    python api_probe.py --month 2027-01 --currency eur --raw
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import sys
from pathlib import Path

import requests

API_URL = "https://api.travelpayouts.com/aviasales/v3/prices_for_dates"
AVIASALES_BASE = "https://www.aviasales.com"


def load_dotenv(path: Path) -> None:
    """Minimal .env loader (KEY=VALUE lines) so we don't need python-dotenv."""
    if not path.exists():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


def next_month(today: dt.date) -> str:
    year, month = (today.year + 1, 1) if today.month == 12 else (today.year, today.month + 1)
    return f"{year:04d}-{month:02d}"


def fetch(token: str, month: str, currency: str, limit: int, market: str | None) -> dict:
    params = {
        "origin": "BUD",
        "departure_at": month,
        "return_at": month,
        "one_way": "false",
        "direct": "false",
        "sorting": "price",
        "currency": currency,
        "limit": limit,
        "page": 1,
    }
    if market:
        params["market"] = market
    headers = {"X-Access-Token": token, "Accept-Encoding": "gzip, deflate"}
    resp = requests.get(API_URL, params=params, headers=headers, timeout=30)
    print(f"HTTP {resp.status_code}  ({resp.url.split('?')[0]})")
    resp.raise_for_status()
    return resp.json()


def short_dt(value: str | None) -> str:
    if not value:
        return "-"
    try:
        d = dt.datetime.fromisoformat(value)
        return d.strftime("%m-%d %a %H:%M")
    except ValueError:
        return value


def print_table(data: list[dict], currency: str) -> None:
    if not data:
        print("No results.")
        return
    header = f"{'#':>3}  {'DEST':<4} {'PRICE':>10} {'CUR':<3}  {'DEPART':<16} {'RETURN':<16} {'AL':<3} {'STOPS':<5} LINK"
    print(header)
    print("-" * len(header))
    for i, t in enumerate(data, 1):
        stops = f"{t.get('transfers', '?')}/{t.get('return_transfers', '?')}"
        link = AVIASALES_BASE + t["link"] if t.get("link") else "-"
        print(
            f"{i:>3}  {t.get('destination', '?'):<4} {t.get('price', 0):>10,} {currency.upper():<3}  "
            f"{short_dt(t.get('departure_at')):<16} {short_dt(t.get('return_at')):<16} "
            f"{t.get('airline', '?'):<3} {stops:<5} {link}"
        )


def main() -> int:
    parser = argparse.ArgumentParser(description="Probe Travelpayouts prices_for_dates from BUD")
    parser.add_argument("--month", default=next_month(dt.date.today()), help="YYYY-MM (default: next month)")
    parser.add_argument("--currency", default="huf", help="price currency (default: huf)")
    parser.add_argument("--limit", type=int, default=50, help="max results (API max 1000)")
    parser.add_argument("--market", default=None, help="data market, e.g. hu (default: API decides)")
    parser.add_argument("--raw", action="store_true", help="also print the raw JSON response")
    args = parser.parse_args()

    load_dotenv(Path(__file__).with_name(".env"))
    token = os.environ.get("TRAVELPAYOUTS_TOKEN")
    if not token:
        print("TRAVELPAYOUTS_TOKEN is missing. Create a .env file (see .env.example).", file=sys.stderr)
        return 1

    print(f"Query: BUD -> anywhere, round trip, departure & return in {args.month}, currency={args.currency}")
    body = fetch(token, args.month, args.currency, args.limit, args.market)

    if args.raw:
        print(json.dumps(body, indent=2, ensure_ascii=False))

    if not body.get("success"):
        print(f"API error: {body.get('error')}", file=sys.stderr)
        return 1

    data = body.get("data") or []
    print(f"success={body.get('success')}  currency={body.get('currency')}  results={len(data)}\n")
    print_table(data, body.get("currency") or args.currency)
    print("\nNote: cached prices (searches from the last ~48h), not live. Check the link for the current price.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
