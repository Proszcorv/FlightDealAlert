"""Goal watcher: looks for tickets for the concrete trips in goals.json, daily.

Writes docs/celok/ and state/goals.json, and the text of a GitHub Issue when a goal
has news (first price for a destination, new best price, or a clear price drop).

Usage:
    python goal_watch.py --dry-run           # fetch and print only, write nothing
    python goal_watch.py --issue-dir out     # also write out/issue_title.txt + out/issue_body.md
"""

from __future__ import annotations

import argparse
import datetime as dt
import os
import sys
from pathlib import Path

import requests

from deal_alert import DOCS_DIR, ROOT, site_url
from flightdeals import api, config, fmt, goals, state

GOALS_FILE = ROOT / "goals.json"
STATE_FILE = ROOT / "state" / "goals.json"


def fetch_goal(session: requests.Session, token: str, goal: dict, today: dt.date) -> list[dict]:
    start, end = goals.search_window(goal, today)
    raw: list[dict] = []
    for dest in goal["destinations"]:
        for month in api.months_between(start, end):
            raw.extend(api.fetch_month(session, token, month, dest["code"]))
    return raw


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--dry-run", action="store_true", help="only print results; write no page, state or issue")
    parser.add_argument("--issue-dir", type=Path, help="write issue_title.txt + issue_body.md here if there is news")
    parser.add_argument("--docs-dir", type=Path, default=DOCS_DIR, help="site folder (the page goes to <docs>/celok)")
    parser.add_argument("--state-file", type=Path, default=STATE_FILE, help="announced prices and price history")
    args = parser.parse_args()

    api.load_dotenv(ROOT / ".env")
    token = os.environ.get("TRAVELPAYOUTS_TOKEN")
    if not token:
        print("TRAVELPAYOUTS_TOKEN is missing (set it in .env or as an environment variable).", file=sys.stderr)
        return 1

    today = dt.date.today()
    active = [g for g in goals.load(GOALS_FILE) if goals.is_active(g, today)]
    session = requests.Session()
    session.headers["Accept-Encoding"] = "gzip, deflate"

    all_state = state.load(args.state_file)
    page_goals = []
    news = []
    for goal in active:
        trips = goals.find_trips(fetch_goal(session, token, goal, today), goal, today)
        goal_state = all_state.setdefault(goal["id"], {})
        goal_news = goals.select_news(trips, goal_state.get("announced", {}))
        goals.update_state(goal_state, trips, goal_news, today)
        if goal_news:
            news.append((goal, goal_news))
        page_goals.append({**goal, "trips": trips, "history": goal_state["history"]})

        matches = sum(t["match"] for t in trips)
        print(f"\n=== {goal['title']}: {matches} match, {len(trips) - matches} near, {len(goal_news)} to announce ===")
        for t in trips:
            print(f"  {'MATCH' if t['match'] else 'near '}  {fmt.price(t['price']):>10}  {t['dest']}  "
                  f"{fmt.day(t['dep_date'])} -> {fmt.day(t['ret_date'])}  {t['nights']} éj, {fmt.stops(t)}  "
                  f"[ár látva: {t['seen'] or '?'}]")

    if args.dry_run:
        print("\n--dry-run: nothing written.")
        return 0

    goals.write_page(args.docs_dir / "celok", {
        "generated_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "origin": config.ORIGIN,
        "price_step": goals.PRICE_STEP,
        "goals": page_goals,
    })
    if news and args.issue_dir:
        title, body = goals.build_issue(news, site_url())
        args.issue_dir.mkdir(parents=True, exist_ok=True)
        (args.issue_dir / "issue_title.txt").write_text(title, encoding="utf-8")
        (args.issue_dir / "issue_body.md").write_text(body, encoding="utf-8")
        print(f"Wrote issue text to {args.issue_dir}")
    state.save(args.state_file, all_state)
    print("Wrote goal page and state.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
