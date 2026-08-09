"""CSV-backed storage helpers for spendlog category budgets."""

from __future__ import annotations

import csv
from pathlib import Path

BUDGETS_HEADER = ["category", "amount"]


def read_budgets(path: Path) -> dict[str, float]:
    """Return a mapping of category -> budget amount. Empty if no file."""
    if not path.exists():
        return {}
    with path.open("r", newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        return {row["category"]: float(row["amount"]) for row in reader}


def write_budgets(path: Path, budgets: dict[str, float]) -> None:
    """Overwrite the budgets CSV with the given category -> amount mapping."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(BUDGETS_HEADER)
        for category in sorted(budgets):
            writer.writerow([category, f"{budgets[category]:.2f}"])


def set_budget(path: Path, category: str, amount: float) -> None:
    """Set (create or overwrite) the budget for one category."""
    budgets = read_budgets(path)
    budgets[category] = amount
    write_budgets(path, budgets)
