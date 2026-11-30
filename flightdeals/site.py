"""Generates the GitHub Pages site in docs/."""

from __future__ import annotations

import json
import shutil
from pathlib import Path

TEMPLATE = Path(__file__).with_name("site_template.html")


def load_previous_prices(deals_json: Path) -> dict[str, int]:
    """key -> price from the previous run's deals.json (empty if missing/broken)."""
    try:
        data = json.loads(deals_json.read_text(encoding="utf-8"))
        return {d["key"]: d["price"] for d in data.get("deals", [])}
    except (OSError, ValueError, KeyError, TypeError):
        return {}


def annotate_changes(deals: list[dict], previous: dict[str, int]) -> None:
    """Adds prev_price and change ('new' / 'down' / 'up' / 'same') to every deal."""
    for d in deals:
        prev = previous.get(d["key"])
        d["prev_price"] = prev
        if prev is None:
            d["change"] = "new" if previous else "same"  # first run: nothing is "new"
        elif d["price"] < prev:
            d["change"] = "down"
        elif d["price"] > prev:
            d["change"] = "up"
        else:
            d["change"] = "same"


def write_site(docs_dir: Path, payload: dict) -> None:
    """Rewrites docs/ completely: index.html, deals.json, .nojekyll."""
    if docs_dir.exists():
        shutil.rmtree(docs_dir)
    docs_dir.mkdir(parents=True)
    shutil.copyfile(TEMPLATE, docs_dir / "index.html")
    (docs_dir / "deals.json").write_text(
        json.dumps(payload, ensure_ascii=False, separators=(",", ":")), encoding="utf-8"
    )
    (docs_dir / ".nojekyll").write_text("", encoding="utf-8")
