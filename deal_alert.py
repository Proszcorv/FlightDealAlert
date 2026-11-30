"""Flight Deal Alert: cheap round trips from BUD for the next ~120 days.

Fetches cached prices from the Travelpayouts API, marks weekend deals and super
deals (rules in flightdeals/config.py), prints them, regenerates the GitHub
Pages site in docs/, and writes the text of a GitHub Issue for deals that were
not announced before (state in state/seen_deals.json).

Usage:
    python deal_alert.py --dry-run           # fetch and print only, write nothing
    python deal_alert.py                     # also write docs/ and state
    python deal_alert.py --issue-dir out     # also write out/issue_title.txt + out/issue_body.md
"""

from __future__ import annotations

import argparse
import datetime as dt
import os
import sys
from pathlib import Path

import requests

from flightdeals import api, config, fmt, issue, rules, site, state

ROOT = Path(__file__).resolve().parent
DOCS_DIR = ROOT / "docs"
STATE_FILE = ROOT / "state" / "seen_deals.json"


def print_deals(title: str, deals: list[dict], places: dict[str, dict]) -> None:
    print(f"\n=== {title} ({len(deals)}) ===")
    if not deals:
        print("  nincs találat")
        return
    for d in deals:
        print(
            f"  {fmt.price(d['price']):>10}  {fmt.place_name(d['dest'], places)} ({d['dest']})  "
            f"{fmt.day(d['dep_date'])} -> {fmt.day(d['ret_date'])}  "
            f"{d['nights']} éj, {d['workdays']} munkanap, {fmt.stops(d)}  "
            f"[ár látva: {d['seen'] or '?'}]  {d['link'] or ''}"
        )


def site_url() -> str | None:
    """GitHub Pages URL when running in GitHub Actions (owner.github.io/repo/)."""
    repo = os.environ.get("GITHUB_REPOSITORY")
    if not repo or "/" not in repo:
        return None
    owner, name = repo.split("/", 1)
    return f"https://{owner.lower()}.github.io/{name}/"


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--dry-run", action="store_true", help="only print results; write no docs, state or issue")
    parser.add_argument("--issue-dir", type=Path, help="write issue_title.txt + issue_body.md here if there are new deals")
    parser.add_argument("--state-file", type=Path, default=STATE_FILE, help="announced-deals state file")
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
    if not raw:
        print("No tickets returned at all - not touching docs/ or state.", file=sys.stderr)
        return 1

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
    print_deals(f"Hétvégi deal (Cs/P -> V, < {fmt.price(config.WEEKEND_MAX_PRICE)})", weekend, places)
    print_deals(
        f"Szuper deal (< {fmt.price(config.SUPER_MAX_PRICE)}, max {config.SUPER_MAX_WORKDAYS} munkanap, "
        "célállomásonként a legolcsóbb)",
        super_deals,
        places,
    )
    print("\nFigyelem: gyorsítótárazott árak, nem élők. A linken ellenőrizd az aktuális árat.")

    # Announcement candidates: every weekend deal + cheapest super deal per destination
    candidates = list({d["key"]: d for d in weekend + super_deals}.values())
    seen = state.load(args.state_file)
    state.prune(seen, today)
    new = state.select_new(candidates, seen)
    print(f"\nNew or noticeably cheaper since last announcement: {len(new)}")

    if args.dry_run:
        print("--dry-run: nothing written.")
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
    print(f"Wrote docs/ ({len(deals)} trips)")

    if new and args.issue_dir:
        title, body = issue.build(new, places, today, site_url())
        args.issue_dir.mkdir(parents=True, exist_ok=True)
        (args.issue_dir / "issue_title.txt").write_text(title, encoding="utf-8")
        (args.issue_dir / "issue_body.md").write_text(body, encoding="utf-8")
        print(f"Wrote issue text to {args.issue_dir}")

    state.mark(seen, new, today)
    state.save(args.state_file, seen)
    print(f"Saved state ({len(seen)} announced trips)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
