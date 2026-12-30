"""Goal watching: concrete trips we want to take (goals.json), checked daily.

Unlike the general deals, a goal has fixed destinations, a departure window and a
trip length. Everything in goals.json ends up on the public site.
"""

from __future__ import annotations

import datetime as dt
import json
import shutil
from pathlib import Path

from . import config, fmt, rules

TEMPLATE = Path(__file__).with_name("goals_template.html")

# Trips that miss the goal a little are shown on the page, but never announced
NEAR_DAYS = 7
NEAR_NIGHTS_MIN = 2
NEAR_NIGHTS_MAX = 7

# Price decides first; within the same 5 000 Ft step the closer island wins
PRICE_STEP = 5_000

# A new overall best must beat the announced best by at least 3%, so 100 Ft changes stay quiet
BEST_DROP_RATIO = 0.97


def load(path: Path) -> list[dict]:
    goals = json.loads(path.read_text(encoding="utf-8"))["goals"]
    ids = [g["id"] for g in goals]
    if len(ids) != len(set(ids)):
        raise ValueError("goals.json: goal ids must be unique")
    for g in goals:
        if dt.date.fromisoformat(g["depart_from"]) > dt.date.fromisoformat(g["depart_to"]):
            raise ValueError(f"goals.json: {g['id']}: depart_from is after depart_to")
        if not 0 < g["nights_min"] <= g["nights_max"]:
            raise ValueError(f"goals.json: {g['id']}: bad nights_min / nights_max")
    return goals


def is_active(goal: dict, today: dt.date) -> bool:
    return dt.date.fromisoformat(goal["depart_to"]) >= today


def search_window(goal: dict, today: dt.date) -> tuple[dt.date, dt.date]:
    """Departure dates to look at, including the near misses."""
    slack = dt.timedelta(days=NEAR_DAYS)
    start = dt.date.fromisoformat(goal["depart_from"]) - slack
    return max(start, today), dt.date.fromisoformat(goal["depart_to"]) + slack


def is_match(trip: dict, goal: dict) -> bool:
    return (
        goal["depart_from"] <= trip["dep_date"] <= goal["depart_to"]
        and goal["nights_min"] <= trip["nights"] <= goal["nights_max"]
        and (goal.get("max_price") is None or trip["price"] <= goal["max_price"])
    )


def find_trips(raw: list[dict], goal: dict, today: dt.date) -> list[dict]:
    """Matches and near misses, best first. Adds km and match to every trip."""
    start, end = search_window(goal, today)
    km = {d["code"]: d["km"] for d in goal["destinations"]}
    trips = []
    for trip in rules.dedupe([t for t in (rules.normalize(r, start, end) for r in raw) if t]):
        if trip["dest"] not in km:
            continue
        trip["km"] = km[trip["dest"]]
        trip["match"] = is_match(trip, goal)
        if trip["match"] or NEAR_NIGHTS_MIN <= trip["nights"] <= NEAR_NIGHTS_MAX:
            trips.append(trip)
    return sorted(trips, key=lambda t: (not t["match"], t["price"] // PRICE_STEP, t["km"], t["price"]))


def select_news(trips: list[dict], announced: dict[str, int]) -> list[dict]:
    """The cheapest match per destination, if it is worth an e-mail.

    `announced` is destination -> lowest announced price. Sets trip["reason"] and
    trip["announced_price"].
    """
    best_before = min(announced.values(), default=None)
    news = []
    for trip in rules.cheapest_per_destination([t for t in trips if t["match"]]):
        before = announced.get(trip["dest"])
        if best_before is not None and trip["price"] <= best_before * BEST_DROP_RATIO:
            reason = "új legjobb ár"
        elif before is None:
            reason = "első ár"
        elif trip["price"] <= before * config.NOTIFY_DROP_RATIO:
            reason = "olcsóbb lett"
        else:
            continue
        news.append({**trip, "reason": reason, "announced_price": before})
    return news


def update_state(goal_state: dict, trips: list[dict], news: list[dict], today: dt.date) -> None:
    """Records announced prices and today's cheapest match per destination."""
    announced = goal_state.setdefault("announced", {})
    for trip in news:
        announced[trip["dest"]] = min(trip["price"], announced.get(trip["dest"], trip["price"]))
    history = goal_state.setdefault("history", {})
    for trip in rules.cheapest_per_destination([t for t in trips if t["match"]]):
        history.setdefault(trip["dest"], {})[today.isoformat()] = trip["price"]


def build_issue(news: list[tuple[dict, list[dict]]], site_url: str | None) -> tuple[str, str]:
    """Title + Markdown body. `news` is (goal, trips) pairs, trips never empty."""
    goal, trips = min(news, key=lambda pair: pair[1][0]["price"])
    names = {d["code"]: d["name"] for d in goal["destinations"]}
    top = trips[0]
    title = f"🎯 {names[top['dest']]} {fmt.price(top['price'])}/fő – {goal['title']}"

    body = [
        "Az árak **1 főre, oda-vissza** értendők, és pár naposak lehetnek. "
        "A sziget nevére kattintva látod az aktuális árat.",
        "",
    ]
    if site_url:
        body += [f"🔎 [Minden találat és szállás a céloldalon]({site_url}celok/)", ""]
    for goal, trips in news:
        names = {d["code"]: d["name"] for d in goal["destinations"]}
        body += [f"### {goal['title']}", ""]
        for t in trips:
            name = f"[{names[t['dest']]}]({t['link']})" if t.get("link") else names[t["dest"]]
            head = f"**{fmt.nowrap(fmt.price(t['price']))} · {name}** ({t['reason']}"
            if t["announced_price"]:
                head += f", korábban {fmt.nowrap(fmt.price(t['announced_price']))}"
            details = [f"{t['nights']} éj", fmt.stops(t)]
            if goal["adults"] > 1:
                details.append(f"{goal['adults']} főre {fmt.price(t['price'] * goal['adults'])}")
            if t.get("seen"):
                details.append(f"ár látva: {fmt.date_long(t['seen'])}")
            dates = (
                f"{fmt.nowrap(fmt.day_long(t['dep_date']) + ' ' + fmt.time(t['dep']))} → "
                f"{fmt.nowrap(fmt.day_long(t['ret_date']) + ' ' + fmt.time(t['ret']))}"
            )
            body += ["<br>".join([head + ")", dates, " · ".join(fmt.nowrap(x) for x in details)]), ""]
    body += [
        "---",
        "",
        "Akkor szólok, ha egy szigetre megjelenik az első ár, ha új legjobb ár van, vagy ha egy sziget "
        f"legalább {round((1 - config.NOTIFY_DROP_RATIO) * 100)}%-kal olcsóbb lett. "
        "Ezt az issue-t nyugodtan lezárhatod.",
    ]
    return title, "\n".join(body) + "\n"


def write_page(out_dir: Path, payload: dict) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(TEMPLATE, out_dir / "index.html")
    (out_dir / "goals.json").write_text(
        json.dumps(payload, ensure_ascii=False, separators=(",", ":")), encoding="utf-8"
    )
