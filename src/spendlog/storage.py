"""CSV-backed storage helpers for spendlog."""

from __future__ import annotations

import csv
from datetime import datetime
from pathlib import Path

EXPENSES_HEADER = ["date", "amount", "category", "note"]


def default_csv_path() -> Path:
    """Return the default location of the expenses CSV, relative to cwd."""
    return Path("data/expenses.csv")


def default_budgets_csv_path() -> Path:
    """Return the default location of the budgets CSV, relative to cwd."""
    return Path("data/budgets.csv")


def parse_date(value: str) -> str:
    """Validate a YYYY-MM-DD date string, returning it normalized."""
    try:
        dt = datetime.strptime(value, "%Y-%m-%d")
    except ValueError as exc:
        raise ValueError(
            f"invalid date {value!r}, expected format YYYY-MM-DD"
        ) from exc
    return dt.strftime("%Y-%m-%d")


def parse_amount(value: str) -> float:
    """Validate an amount string, returning it as a positive float."""
    try:
        amount = float(value)
    except ValueError as exc:
        raise ValueError(f"invalid amount {value!r}, expected a number") from exc
    if amount <= 0:
        raise ValueError(f"invalid amount {value!r}, must be greater than 0")
    return amount


def parse_month(value: str) -> str:
    """Validate a YYYY-MM month string, returning it normalized."""
    try:
        dt = datetime.strptime(value, "%Y-%m")
    except ValueError as exc:
        raise ValueError(
            f"invalid month {value!r}, expected format YYYY-MM"
        ) from exc
    return dt.strftime("%Y-%m")


def ensure_csv(path: Path) -> None:
    """Create the CSV file with a header row if it doesn't already exist."""
    if path.exists():
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(EXPENSES_HEADER)


def append_expense(
    path: Path, date: str, amount: float, category: str, note: str
) -> None:
    """Append one expense row to the CSV, creating it (with header) if needed."""
    ensure_csv(path)
    with path.open("a", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow([date, f"{amount:.2f}", category, note])


def read_expenses(path: Path) -> list[dict]:
    """Read all expenses from the CSV, converting amount to float."""
    if not path.exists():
        return []
    with path.open("r", newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        rows = []
        for row in reader:
            row["amount"] = float(row["amount"])
            rows.append(row)
    return rows
