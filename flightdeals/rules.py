"""Turning raw API tickets into deals and classifying them."""

from __future__ import annotations

import datetime as dt
from urllib.parse import parse_qs, urlsplit

from . import config


def local_date(iso: str) -> dt.date:
    """API timestamps carry the local UTC offset, so the first 10 chars are the local date."""
    return dt.date.fromisoformat(iso[:10])


def count_workdays(dep: dt.date, ret: dt.date) -> int:
    """Mon-Fri days between departure and return, both included. Holidays are ignored."""
    return sum(1 for i in range((ret - dep).days + 1) if (dep + dt.timedelta(days=i)).weekday() < 5)


def search_date_from_link(link: str) -> str | None:
    """The API link has search_date=DDMMYYYY: when this price was seen. Returns YYYY-MM-DD."""
    value = parse_qs(urlsplit(link).query).get("search_date", [None])[0]
    if not value or len(value) != 8:
        return None
    try:
        return dt.date(int(value[4:]), int(value[2:4]), int(value[:2])).isoformat()
    except ValueError:
        return None


def is_weekend(deal: dict) -> bool:
    dep = dt.date.fromisoformat(deal["dep_date"])
    ret = dt.date.fromisoformat(deal["ret_date"])
    return (
        dep.weekday() in config.WEEKEND_DEPARTURE_WEEKDAYS
        and ret.weekday() == config.WEEKEND_RETURN_WEEKDAY
        and deal["nights"] <= 3
        and deal["price"] < config.WEEKEND_MAX_PRICE
    )


def is_super(deal: dict) -> bool:
    return (
        deal["nights"] >= 1
        and deal["workdays"] <= config.SUPER_MAX_WORKDAYS
        and deal["price"] < config.SUPER_MAX_PRICE
    )


def normalize(raw: dict, today: dt.date, window_end: dt.date) -> dict | None:
    """Flatten one API ticket. Returns None if outside the date window or malformed."""
    try:
        dep = local_date(raw["departure_at"])
        ret = local_date(raw["return_at"])
        price = int(raw["price"])
        dest = raw["destination"]
    except (KeyError, TypeError, ValueError):
        return None
    if dep < today or dep > window_end or ret < dep:
        return None

    link = raw.get("link") or ""
    # The bare search path (e.g. /search/BUD0512MIL08121) opens a fresh search for these
    # dates on Aviasales, which is what we want for checking the live price.
    search_path = urlsplit(link).path
    deal = {
        "key": f"{dest}|{dep.isoformat()}|{ret.isoformat()}",
        "dest": dest,
        "dest_airport": raw.get("destination_airport"),
        "origin_airport": raw.get("origin_airport"),
        "price": price,
        "airline": raw.get("airline"),
        "dep": raw["departure_at"],
        "ret": raw["return_at"],
        "dep_date": dep.isoformat(),
        "ret_date": ret.isoformat(),
        "nights": (ret - dep).days,
        "workdays": count_workdays(dep, ret),
        "stops_to": raw.get("transfers"),
        "stops_back": raw.get("return_transfers"),
        "dur_to": raw.get("duration_to"),
        "dur_back": raw.get("duration_back"),
        "seen": search_date_from_link(link),
        "link": config.AVIASALES_BASE + search_path if search_path else None,
    }
    deal["weekend"] = is_weekend(deal)
    deal["super"] = is_super(deal)
    return deal


def dedupe(deals: list[dict]) -> list[dict]:
    """Keep the cheapest ticket per destination + date pair."""
    best: dict[str, dict] = {}
    for d in deals:
        if d["key"] not in best or d["price"] < best[d["key"]]["price"]:
            best[d["key"]] = d
    return sorted(best.values(), key=lambda d: (d["price"], d["dep_date"]))


def cheapest_per_destination(deals: list[dict]) -> list[dict]:
    best: dict[str, dict] = {}
    for d in deals:
        if d["dest"] not in best or d["price"] < best[d["dest"]]["price"]:
            best[d["dest"]] = d
    return sorted(best.values(), key=lambda d: d["price"])
