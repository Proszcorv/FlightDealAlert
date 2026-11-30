"""Shared Hungarian formatting helpers."""

from __future__ import annotations

import datetime as dt

WEEKDAYS_HU = ["H", "K", "Sze", "Cs", "P", "Szo", "V"]


def price(value: int) -> str:
    return f"{value:,}".replace(",", " ") + " Ft"


def day(iso_date: str) -> str:
    d = dt.date.fromisoformat(iso_date)
    return f"{d:%m.%d.} {WEEKDAYS_HU[d.weekday()]}"


def time(iso: str | None) -> str:
    return iso[11:16] if iso and len(iso) >= 16 else ""


def stops(deal: dict) -> str:
    if deal.get("stops_to") == 0 and deal.get("stops_back") == 0:
        return "közvetlen"
    return f"átszállás {deal.get('stops_to', '?')}/{deal.get('stops_back', '?')}"


def place_name(code: str, places: dict[str, dict]) -> str:
    p = places.get(code)
    if not p:
        return code
    return f"{p['name']}, {p['country']}" if p.get("country") else p["name"]
