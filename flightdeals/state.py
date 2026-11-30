"""Remembers which deals were already announced (state/seen_deals.json)."""

from __future__ import annotations

import datetime as dt
import json
from pathlib import Path

from . import config


def load(path: Path) -> dict[str, dict]:
    """key -> {"price": int, "notified": "YYYY-MM-DD", "dep_date": "YYYY-MM-DD"}."""
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def save(path: Path, seen: dict[str, dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(seen, ensure_ascii=False, indent=1, sort_keys=True) + "\n", encoding="utf-8")


def prune(seen: dict[str, dict], today: dt.date) -> None:
    """Forget trips whose departure has passed."""
    for key in [k for k, v in seen.items() if v.get("dep_date", "9999") < today.isoformat()]:
        del seen[key]


def select_new(candidates: list[dict], seen: dict[str, dict]) -> list[dict]:
    """Deals never announced, or whose price fell enough since the last announcement.

    Sets deal["announced_price"] to the earlier announced price for price drops.
    """
    out = []
    for d in candidates:
        prev = seen.get(d["key"])
        if prev is None:
            d["announced_price"] = None
            out.append(d)
        elif d["price"] <= prev["price"] * config.NOTIFY_DROP_RATIO:
            d["announced_price"] = prev["price"]
            out.append(d)
    return out


def mark(seen: dict[str, dict], deals: list[dict], today: dt.date) -> None:
    for d in deals:
        seen[d["key"]] = {"price": d["price"], "notified": today.isoformat(), "dep_date": d["dep_date"]}
