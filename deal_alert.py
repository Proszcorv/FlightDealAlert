"""Flight Deal Alert: cheap round trips from BUD for the next ~120 days.

Fetches cached prices from the Travelpayouts API, marks weekend deals and super
deals (rules in flightdeals/config.py), prints them and regenerates the GitHub
Pages site in docs/.

Usage:
    python deal_alert.py            # fetch, print, write docs/
    python deal_alert.py --dry-run  # fetch and print only, write nothing
"""

from __future__ import annotations

import argparse
import datetime as dt
import os
import sys
from pathlib import Path

import requests

from flightdeals import api, config, rules, site

ROOT = Path(__file__).resolve().parent
DOCS_DIR = ROOT / "docs"
WEEKDAYS_HU = ["H", "K", "Sze", "Cs", "P", "Szo", "V"]


def fmt_price(value: int) -> str:
    return f"{value:,}".replace(",", " ") + " Ft"


def fmt_day(iso_date: str) -> str:
    d = dt.date.fromisoformat(iso_date)
    return f"{d:%m.%d} {WEEKDAYS_HU[d.weekday()]}"


def print_deals(title: str, deals: list[dict], places: dict[str, dict]) -> None:
    print(f"\n=== {title} ({len(deals)}) ===")
    if not deals:
        print("  nincs találat")
        return
    for d in deals:
        name = places.get(d["dest"], {}).get("name", d["dest"])
        print(
            f"  {fmt_price(d['price']):>10}  {name} ({d['dest']})  "
            f"{fmt_day(d['dep_date'])} -> {fmt_day(d['ret_date'])}  "
            f"{d['nights']} éj, {d['workdays']} munkanap, átszállás {d['stops_to']}/{d['stops_back']}  "
            f"[ár látva: {d['seen'] or '?'}]  {d['link'] or ''}"
        )


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--dry-run", action="store_true", help="only print results, do not write docs/")
    args = parser.parse_args()

    api.load_dotenv(ROOT / ".env")
    token = os.environ.get("TRAVELPAYOUTS_TOKEN")
    if not token:
        print("TRAVELPAYOUTS_TOKEN is missing (set it in .env or as an environment variable).", file=sys.stderr)
        return 1

    today = dt.date.today()
    window_end = today + dt.timedelta(days=config.WINDOW_DAYS)
    session = requests.Session()
    session.headers["Accept-Encoding"] = "gzip, deflate"

    raw: list[dict] = []
    for month in api.months_between(today, window_end):
        tickets = api.fetch_month(session, token, month)
        print(f"{month}: {len(tickets)} tickets")
        raw.extend(tickets)

    deals = rules.dedupe([d for d in (rules.normalize(t, today, window_end) for t in raw) if d])
    cities, countries = api.fetch_places(session)
    places = {
        code: {"name": cities[code]["name"], "country": countries.get(cities[code]["country_code"] or "", "")}
        for code in {d["dest"] for d in deals}
        if code in cities
    }

    weekend = [d for d in deals if d["weekend"]]
    super_deals = rules.cheapest_per_destination([d for d in deals if d["super"]])
    print(f"\n{len(deals)} unique trips, {len({d['dest'] for d in deals})} destinations, "
          f"departures {today} .. {window_end}")
    print_deals(f"Hétvégi deal (Cs/P -> V, < {fmt_price(config.WEEKEND_MAX_PRICE)})", weekend, places)
    print_deals(
        f"Szuper deal (< {fmt_price(config.SUPER_MAX_PRICE)}, max {config.SUPER_MAX_WORKDAYS} munkanap, "
        "célállomásonként a legolcsóbb)",
        super_deals,
        places,
    )
    print("\nFigyelem: gyorsítótárazott árak, nem élők. A linken ellenőrizd az aktuális árat.")

    if args.dry_run:
        print("\n--dry-run: docs/ not written.")
        return 0

    site.annotate_changes(deals, site.load_previous_prices(DOCS_DIR / "deals.json"))
    payload = {
        "generated_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "origin": config.ORIGIN,
        "currency": config.CURRENCY.upper(),
        "window": {"from": today.isoformat(), "to": window_end.isoformat()},
        "rules": {
            "weekend_max_price": config.WEEKEND_MAX_PRICE,
            "super_max_price": config.SUPER_MAX_PRICE,
            "super_max_workdays": config.SUPER_MAX_WORKDAYS,
        },
        "places": places,
        "deals": deals,
    }
    site.write_site(DOCS_DIR, payload)
    print(f"\nWrote {DOCS_DIR / 'deals.json'} ({len(deals)} trips) and index.html")
    return 0


if __name__ == "__main__":
    sys.exit(main())
