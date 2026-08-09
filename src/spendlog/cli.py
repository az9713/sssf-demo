"""Command-line interface for spendlog."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from spendlog import budgets, storage


def _add_data_file_arg(parser: argparse.ArgumentParser) -> None:
    parser.add_argument(
        "--data-file",
        default=str(storage.default_csv_path()),
        help=argparse.SUPPRESS,
    )


def _add_budgets_file_arg(parser: argparse.ArgumentParser) -> None:
    parser.add_argument(
        "--budgets-file",
        default=str(storage.default_budgets_csv_path()),
        help=argparse.SUPPRESS,
    )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="spendlog", description="Track expenses.")
    subparsers = parser.add_subparsers(dest="command", required=True)

    add_parser = subparsers.add_parser("add", help="Add a new expense")
    add_parser.add_argument("--date", required=True, help="Date (YYYY-MM-DD)")
    add_parser.add_argument("--amount", required=True, help="Amount spent")
    add_parser.add_argument("--category", required=True, help="Expense category")
    add_parser.add_argument("--note", default="", help="Optional note")
    _add_data_file_arg(add_parser)
    add_parser.set_defaults(func=cmd_add)

    list_parser = subparsers.add_parser("list", help="List expenses")
    list_parser.add_argument("--category", default=None, help="Filter by category")
    list_parser.add_argument("--month", default=None, help="Filter by month (YYYY-MM)")
    _add_data_file_arg(list_parser)
    list_parser.set_defaults(func=cmd_list)

    report_parser = subparsers.add_parser("report", help="Report totals per category")
    report_parser.add_argument("--month", required=True, help="Month (YYYY-MM)")
    _add_data_file_arg(report_parser)
    _add_budgets_file_arg(report_parser)
    report_parser.set_defaults(func=cmd_report)

    budget_parser = subparsers.add_parser("budget", help="Manage category budgets")
    budget_subparsers = budget_parser.add_subparsers(
        dest="budget_command", required=True
    )

    budget_set_parser = budget_subparsers.add_parser("set", help="Set a category budget")
    budget_set_parser.add_argument("--category", required=True, help="Expense category")
    budget_set_parser.add_argument("--amount", required=True, help="Monthly budget amount")
    _add_budgets_file_arg(budget_set_parser)
    budget_set_parser.set_defaults(func=cmd_budget_set)

    budget_list_parser = budget_subparsers.add_parser("list", help="List all budgets")
    _add_budgets_file_arg(budget_list_parser)
    budget_list_parser.set_defaults(func=cmd_budget_list)

    return parser


def cmd_add(args: argparse.Namespace) -> int:
    try:
        date = storage.parse_date(args.date)
        amount = storage.parse_amount(args.amount)
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    path = Path(args.data_file)
    storage.append_expense(path, date, amount, args.category, args.note)
    print(f"Added expense: {date}  {amount:.2f}  {args.category}  {args.note}")
    return 0


def cmd_budget_set(args: argparse.Namespace) -> int:
    try:
        amount = storage.parse_amount(args.amount)
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    path = Path(args.budgets_file)
    budgets.set_budget(path, args.category, amount)
    print(f"Set budget: {args.category}  {amount:.2f}")
    return 0


def cmd_budget_list(args: argparse.Namespace) -> int:
    path = Path(args.budgets_file)
    all_budgets = budgets.read_budgets(path)

    if not all_budgets:
        print("No budgets found.")
        return 0

    for category in sorted(all_budgets):
        print(f"{category}: {all_budgets[category]:.2f}")
    return 0


def cmd_list(args: argparse.Namespace) -> int:
    path = Path(args.data_file)
    expenses = storage.read_expenses(path)

    if args.category is not None:
        expenses = [e for e in expenses if e["category"] == args.category]

    if args.month is not None:
        try:
            month = storage.parse_month(args.month)
        except ValueError as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 1
        expenses = [e for e in expenses if e["date"].startswith(month)]

    if not expenses:
        print("No expenses found.")
        return 0

    for e in expenses:
        print(f"{e['date']}  {e['amount']:.2f}  {e['category']}  {e['note']}")
    return 0


def cmd_report(args: argparse.Namespace) -> int:
    try:
        month = storage.parse_month(args.month)
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    path = Path(args.data_file)
    expenses = storage.read_expenses(path)
    expenses = [e for e in expenses if e["date"].startswith(month)]

    totals: dict[str, float] = {}
    for e in expenses:
        totals[e["category"]] = totals.get(e["category"], 0.0) + e["amount"]

    grand_total = 0.0
    for category in sorted(totals):
        total = totals[category]
        grand_total += total
        print(f"{category}: {total:.2f}")

    print(f"Total: {grand_total:.2f}")

    all_budgets = budgets.read_budgets(Path(args.budgets_file))
    if all_budgets:
        print("Budgets:")
        for category in sorted(all_budgets):
            budget_amount = all_budgets[category]
            spent = totals.get(category, 0.0)
            line = f"{category}: {spent:.2f} / {budget_amount:.2f}"
            if spent > budget_amount:
                line += " OVER"
            print(line)

    return 0


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return args.func(args)
