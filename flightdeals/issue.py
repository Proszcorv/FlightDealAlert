"""Builds the GitHub Issue (title + Markdown body) for newly found deals."""

from __future__ import annotations

import datetime as dt

from . import config, fmt


def _row(d: dict, places: dict[str, dict]) -> str:
    price = f"**{fmt.price(d['price'])}**"
    if d.get("announced_price"):
        price += f"<br>↓ korábban {fmt.price(d['announced_price'])}"
    dates = f"{fmt.day(d['dep_date'])} {fmt.time(d['dep'])} → {fmt.day(d['ret_date'])} {fmt.time(d['ret'])}"
    details = f"{d['nights']} éj · {d['workdays']} munkanap · {fmt.stops(d)}"
    link = f"[Ár ellenőrzése]({d['link']})" if d.get("link") else ""
    return (
        f"| {fmt.place_name(d['dest'], places)} ({d['dest']}) | {price} | {dates} | {details} "
        f"| {d.get('seen') or '?'} | {link} |"
    )


def _table(title: str, deals: list[dict], places: dict[str, dict]) -> list[str]:
    if not deals:
        return []
    lines = [f"## {title} ({len(deals)})", "", "| Célállomás | Ár / fő | Időpont | Részletek | Ár látva | |",
             "|---|---:|---|---|---|---|"]
    lines += [_row(d, places) for d in sorted(deals, key=lambda d: d["price"])]
    return lines + [""]


def build(new_deals: list[dict], places: dict[str, dict], today: dt.date, site_url: str | None) -> tuple[str, str]:
    weekend = [d for d in new_deals if d["weekend"]]
    super_only = [d for d in new_deals if d["super"] and not d["weekend"]]
    cheapest = min(d["price"] for d in new_deals)
    title = f"✈️ {len(new_deals)} új olcsó jegy BUD-ból, {fmt.price(cheapest)}/fő-től ({today.isoformat()})"

    body = [
        "> ⚠️ **Gyorsítótárazott árak, nem élők** (más felhasználók elmúlt napokban végzett kereséseiből, lásd „Ár látva”). "
        "Foglalás előtt a linken ellenőrizd az aktuális árat. Az ár **1 főre, oda-vissza** értendő.",
        "",
    ]
    if site_url:
        body += [f"🔎 Az összes jegy böngészhető itt: {site_url}", ""]
    body += _table(f"Hétvégi deal (Cs/P → V, {fmt.price(config.WEEKEND_MAX_PRICE)} alatt)", weekend, places)
    body += _table(
        f"Szuper deal ({fmt.price(config.SUPER_MAX_PRICE)} alatt, max {config.SUPER_MAX_WORKDAYS} munkanap)",
        super_only,
        places,
    )
    body += [
        "---",
        "Egy utazásról csak egyszer szólok, kivéve ha az ára legalább "
        f"{round((1 - config.NOTIFY_DROP_RATIO) * 100)}%-kal tovább csökken. Ezt az issue-t nyugodtan lezárhatod.",
    ]
    return title, "\n".join(body) + "\n"
