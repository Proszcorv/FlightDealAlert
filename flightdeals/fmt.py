"""Shared Hungarian formatting helpers."""

from __future__ import annotations

import datetime as dt

WEEKDAYS_HU = ["H", "K", "Sze", "Cs", "P", "Szo", "V"]
WEEKDAYS_HU_LONG = ["hétfő", "kedd", "szerda", "csütörtök", "péntek", "szombat", "vasárnap"]
MONTHS_HU = ["jan.", "febr.", "márc.", "ápr.", "máj.", "jún.", "júl.", "aug.", "szept.", "okt.", "nov.", "dec."]


def price(value: int) -> str:
    return f"{value:,}".replace(",", " ") + " Ft"


def day(iso_date: str) -> str:
    d = dt.date.fromisoformat(iso_date)
    return f"{d:%m.%d.} {WEEKDAYS_HU[d.weekday()]}"


def date_long(iso_date: str) -> str:
    d = dt.date.fromisoformat(iso_date)
    return f"{MONTHS_HU[d.month - 1]} {d.day}."


def day_long(iso_date: str) -> str:
    return f"{date_long(iso_date)} {WEEKDAYS_HU_LONG[dt.date.fromisoformat(iso_date).weekday()]}"


def nowrap(text: str) -> str:
    """Non-breaking spaces, so narrow e-mail views don't split e.g. '10 259 Ft'."""
    return text.replace(" ", "\u00a0")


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
