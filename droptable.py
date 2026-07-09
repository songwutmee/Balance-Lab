"""Drop table analysis.

Given a weighted loot table, work out each item's real drop chance, the
expected value returned per pull, and how many pulls it takes on average to
get a given item or to collect the whole set. These are closed-form results,
so no simulation is needed for a table of a reasonable size.

A table loads from JSON or CSV. CSV columns are: name, weight, value.
"""
from __future__ import annotations

import csv
import json
from dataclasses import dataclass
from itertools import combinations
from pathlib import Path


@dataclass
class Item:
    name: str
    weight: float
    value: float


@dataclass
class DropTable:
    name: str
    currency: str
    pull_cost: float
    items: list[Item]


def load_table(path) -> DropTable:
    path = Path(path)
    if path.suffix.lower() == ".csv":
        return _load_csv(path)
    return _load_json(path)


def _load_json(path: Path) -> DropTable:
    data = json.loads(path.read_text(encoding="utf-8"))
    items = [
        Item(i["name"], float(i["weight"]), float(i.get("value", 0)))
        for i in data["items"]
    ]
    return DropTable(
        name=data.get("name", path.stem),
        currency=data.get("currency", "gold"),
        pull_cost=float(data.get("pull_cost", 1)),
        items=items,
    )


def _load_csv(path: Path) -> DropTable:
    items = []
    with path.open(newline="", encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            items.append(Item(
                row["name"],
                float(row["weight"]),
                float(row.get("value", 0) or 0),
            ))
    return DropTable(name=path.stem, currency="gold", pull_cost=1, items=items)


def analyze(table: DropTable) -> dict:
    total = sum(i.weight for i in table.items)
    rows = []
    ev = 0.0
    for it in table.items:
        prob = it.weight / total
        ev += prob * it.value
        rows.append({
            "name": it.name,
            "weight": it.weight,
            "prob": prob,
            "value": it.value,
            "pulls_for_one": 1.0 / prob if prob > 0 else float("inf"),
            "cost_for_one": (1.0 / prob) * table.pull_cost if prob > 0 else float("inf"),
        })
    return {
        "rows": rows,
        "ev_per_pull": ev,
        "cost_per_pull": table.pull_cost,
        "roi": ev / table.pull_cost if table.pull_cost else float("inf"),
        "pulls_for_all": _pulls_to_collect_all([r["prob"] for r in rows]),
    }


def _pulls_to_collect_all(probs: list[float]) -> float | None:
    """Expected pulls to get at least one of every item (coupon collector).

    Exact via inclusion-exclusion. Kept for tables up to 16 items, since it
    walks every subset. Returns None for larger tables.
    """
    n = len(probs)
    if n == 0 or n > 16:
        return None
    total = 0.0
    for k in range(1, n + 1):
        sign = 1 if k % 2 == 1 else -1
        for combo in combinations(probs, k):
            s = sum(combo)
            if s > 0:
                total += sign / s
    return total
