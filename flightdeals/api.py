"""Travelpayouts / Aviasales Data API access."""

from __future__ import annotations

import datetime as dt
import os
import time
from pathlib import Path

import requests

from . import config

PRICES_URL = "https://api.travelpayouts.com/aviasales/v3/prices_for_dates"
CITIES_URL = "https://api.travelpayouts.com/data/en/cities.json"
COUNTRIES_URL = "https://api.travelpayouts.com/data/en/countries.json"
PAGE_LIMIT = 1000  # API maximum
MAX_PAGES = 10


def load_dotenv(path: Path) -> None:
    """Minimal .env loader (KEY=VALUE lines). Existing env vars win."""
    if not path.exists():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


def months_between(start: dt.date, end: dt.date) -> list[str]:
    """All YYYY-MM strings from start's month to end's month, inclusive."""
    months = []
    year, month = start.year, start.month
    while (year, month) <= (end.year, end.month):
        months.append(f"{year:04d}-{month:02d}")
        year, month = (year + 1, 1) if month == 12 else (year, month + 1)
    return months


def _get(session: requests.Session, url: str, **kwargs) -> requests.Response:
    """GET with one retry on HTTP 429 (rate limit: 600 req/min for prices_for_dates)."""
    resp = session.get(url, timeout=60, **kwargs)
    if resp.status_code == 429:
        time.sleep(61)
        resp = session.get(url, timeout=60, **kwargs)
    resp.raise_for_status()
    return resp


def fetch_month(session: requests.Session, token: str, month: str, destination: str | None = None) -> list[dict]:
    """Cheapest cached round trips from ORIGIN departing in `month` (any return date), anywhere by default."""
    tickets: list[dict] = []
    for page in range(1, MAX_PAGES + 1):
        params = {
            "origin": config.ORIGIN,
            "departure_at": month,
            "one_way": "false",
            "direct": "false",
            "sorting": "price",
            "currency": config.CURRENCY,
            "limit": PAGE_LIMIT,
            "page": page,
        }
        if destination:
            params["destination"] = destination
        resp = _get(session, PRICES_URL, params=params, headers={"X-Access-Token": token})
        body = resp.json()
        if not body.get("success"):
            raise RuntimeError(f"API error for {month}: {body.get('error')}")
        data = body.get("data") or []
        tickets.extend(data)
        if len(data) < PAGE_LIMIT:
            break
    return tickets


def fetch_places(session: requests.Session) -> tuple[dict[str, dict], dict[str, str]]:
    """City code -> {name, country_code} and country code -> name. Best effort, no token needed."""
    try:
        cities = {
            c["code"]: {"name": c.get("name") or c["code"], "country_code": c.get("country_code")}
            for c in _get(session, CITIES_URL).json()
        }
        countries = {c["code"]: c.get("name") or c["code"] for c in _get(session, COUNTRIES_URL).json()}
        return cities, countries
    except (requests.RequestException, ValueError, KeyError, TypeError) as exc:
        print(f"Warning: could not load city names ({exc}); showing codes only.")
        return {}, {}
