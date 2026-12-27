"""Builds the GitHub Issue (title + Markdown body) for newly found deals."""

from __future__ import annotations

import datetime as dt

from . import config, fmt


def _deal(d: dict, places: dict[str, dict]) -> str:
    """One deal as a short text block. No table: e-mail clients squeeze wide tables unreadably."""
    name = fmt.place_name(d["dest"], places)
    if d.get("link"):
        name = f"[{name}]({d['link']})"
    price = fmt.nowrap(fmt.price(d["price"]))
    head = f"**{price} · {name}**"
    if d.get("announced_price"):
        head += f" (↓ korábban {fmt.nowrap(fmt.price(d['announced_price']))})"
    dates = (
        f"{fmt.nowrap(fmt.day_long(d['dep_date']) + ' ' + fmt.time(d['dep']))} → "
        f"{fmt.nowrap(fmt.day_long(d['ret_date']) + ' ' + fmt.time(d['ret']))}"
    )
    details = [f"{d['nights']} éj", f"{d['workdays']} munkanap", fmt.stops(d)]
    if d.get("seen"):
        details.append(f"ár látva: {fmt.date_long(d['seen'])}")
    return "<br>".join([head, dates, " · ".join(fmt.nowrap(x) for x in details)])


def _section(title: str, rule: str, deals: list[dict], places: dict[str, dict]) -> list[str]:
    if not deals:
        return []
    lines = [f"### {title} ({len(deals)})", f"*{rule}*", ""]
    for d in sorted(deals, key=lambda d: d["price"]):
        lines += [_deal(d, places), ""]
    return lines


def build(new_deals: list[dict], places: dict[str, dict], today: dt.date, site_url: str | None) -> tuple[str, str]:
    weekend = [d for d in new_deals if d["weekend"]]
    super_only = [d for d in new_deals if d["super"] and not d["weekend"]]
    cheapest = min(d["price"] for d in new_deals)
    title = f"✈️ {len(new_deals)} új olcsó jegy BUD-ból, {fmt.price(cheapest)}/fő-től ({today.isoformat()})"

    body = [
        "Az árak **1 főre, oda-vissza** értendők, és pár naposak lehetnek. "
        "A város nevére kattintva látod az aktuális árat.",
        "",
    ]
    if site_url:
        body += [f"🔎 [Az összes jegy böngészése]({site_url})", ""]
    body += _section(
        "Hétvégi deal",
        f"csütörtök/péntek → vasárnap, {fmt.price(config.WEEKEND_MAX_PRICE)} alatt",
        weekend,
        places,
    )
    body += _section(
        "Szuper deal",
        f"bármelyik nap, {fmt.price(config.SUPER_MAX_PRICE)} alatt, max. {config.SUPER_MAX_WORKDAYS} munkanap",
        super_only,
        places,
    )
    body += [
        "---",
        "",
        "Egy utazásról csak egyszer szólok, kivéve ha az ára legalább "
        f"{round((1 - config.NOTIFY_DROP_RATIO) * 100)}%-kal tovább csökken. Ezt az issue-t nyugodtan lezárhatod.",
    ]
    return title, "\n".join(body) + "\n"
