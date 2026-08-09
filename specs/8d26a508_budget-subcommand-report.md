# Plan: monthly category budgets for `spendlog`

## Goal

Add a `budget` subcommand (`budget set`, `budget list`) backed by a new CSV
file `data/budgets.csv`, and make `report --month` budget-aware: for every
category that has a budget, print spent vs budget and an `OVER` marker when
spending exceeds the budget. One budget per category, applying to every
month (no per-month budgets).

This extends the existing `spendlog` package described in
`specs/888e5177_spendlog-cli-tracker.md`. Read the current source before
editing — it already has a clear pattern to follow (argparse subparsers,
`--data-file` test seam, `storage.py` CSV helpers, `parse_amount` validation,
`capsys`-based tests with a `tmp_path` CSV). Do not deviate from that pattern.

Current relevant files (read these first):
- `src/spendlog/cli.py`
- `src/spendlog/storage.py`
- `pyproject.toml` (already configures `pythonpath = ["src"]` for pytest — no changes needed)
- `tests/test_add.py`, `tests/test_list.py`, `tests/test_report.py`, `tests/test_invalid_input.py`
- `.gitignore` (already ignores `data/expenses.csv`)

## Files to touch

```
src/spendlog/storage.py     (extend — add one function)
src/spendlog/budgets.py     (new — budgets CSV read/write)
src/spendlog/cli.py         (extend — new `budget` subcommand + report changes)
.gitignore                  (extend — ignore data/budgets.csv)
tests/test_budget.py        (new)
tests/test_report_budgets.py (new)
```

Do not create `data/budgets.csv` at build time — it is created lazily by
`budget set` (mirroring how `data/expenses.csv` is created lazily by `add`).
`data/.gitkeep` already exists, so the `data/` directory is already tracked.

## `src/spendlog/storage.py` — extend

Add one function alongside the existing `default_csv_path`:

```python
def default_budgets_csv_path() -> Path:
    """Return the default location of the budgets CSV, relative to cwd."""
    return Path("data/budgets.csv")
```

No other changes to `storage.py`. Reuse the existing `parse_amount(value)` to
validate budget amounts — it already rejects non-numeric strings and
non-positive numbers with a `ValueError`, which is the correct semantics for
a budget amount too (a budget of 0 or less makes no sense). Do not write a
second amount parser.

## `src/spendlog/budgets.py` — new file

CSV-backed storage for budgets, one row per category, header
`["category", "amount"]`. Because "setting again overwrites" is a spec
requirement, model budgets in memory as a `dict[str, float]` keyed by
category and always rewrite the whole file on `set_budget` (there is no
need for in-place CSV editing — read everything, mutate the dict, write
everything back, sorted by category for deterministic file contents).

```python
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
```

## `src/spendlog/cli.py` — extend

1. Add the import: `from spendlog import budgets` (next to the existing
   `from spendlog import storage`).

2. Add a `--budgets-file` test seam, mirroring `_add_data_file_arg`:

```python
def _add_budgets_file_arg(parser: argparse.ArgumentParser) -> None:
    parser.add_argument(
        "--budgets-file",
        default=str(storage.default_budgets_csv_path()),
        help=argparse.SUPPRESS,
    )
```

3. In `build_parser()`, add a `budget` subcommand with its own nested
   subparsers `set` and `list` (same style as the top-level
   `add_subparsers`):

```python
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
```

   Also add `_add_budgets_file_arg(report_parser)` to the existing
   `report_parser` block (in addition to the `_add_data_file_arg` it already
   has), so `report` can read both the expenses file and the budgets file,
   each independently overridable in tests.

4. Add the two new command handlers, near `cmd_add`/`cmd_list`:

```python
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
```

5. Modify `cmd_report` to append a budgets section **after** the existing
   per-category totals and `Total:` line (do not change any existing
   report output — this is purely additive). Insert before the final
   `return 0`:

```python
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
```

   Notes on this exact behavior (do not re-litigate):
   - The `Budgets:` section is only printed when at least one budget exists
     at all (regardless of month) — an empty budgets file means no section.
   - Every budgeted category is listed, sorted alphabetically, even if it
     had zero spending in the reported month (`spent` defaults to `0.00`
     via `totals.get(category, 0.0)`).
   - Format is exactly `f"{category}: {spent:.2f} / {budget_amount:.2f}"`,
     with a literal `" OVER"` suffix appended (note the leading space) only
     when `spent > budget_amount` (strictly greater — spending exactly at
     budget is NOT over).

6. No changes to `main()` — the existing `args.func(args)` dispatch already
   works for nested subparsers since `set_defaults(func=...)` is called on
   the leaf (`set`/`list`) parsers.

## `.gitignore` — extend

Add a line `data/budgets.csv` (next to the existing `data/expenses.csv`
line) so a real run of `budget set` doesn't get committed.

## Tests

Follow the existing style exactly: import `main` from `spendlog.cli`, use
`tmp_path` for isolated CSV files, use `capsys` to capture stdout/stderr,
assert on return codes.

### `tests/test_budget.py` (new)

- `test_budget_set_creates_file_with_header_and_row`: call
  `main(["budget", "set", "--budgets-file", str(budgets_path), "--category", "groceries", "--amount", "200"])`,
  assert `rc == 0`, assert file exists, assert its lines are
  `["category,amount", "groceries,200.00"]`.
- `test_budget_set_overwrites_existing_category`: call `budget set` for
  `groceries` at `200`, then again at `150`; assert the file still has
  exactly 2 lines (header + one row) and the row is `groceries,150.00`
  (no duplicate row for the category).
- `test_budget_list_prints_all_budgets`: set budgets for `groceries` (200)
  and `transport` (100), then call `budget list`; assert stdout contains
  `groceries: 200.00` and `transport: 100.00`.
- `test_budget_list_empty_prints_message`: call `budget list` against a
  budgets file that was never created; assert `rc == 0` and stdout contains
  `No budgets found.`.
- `test_budget_set_invalid_amount_exits_nonzero`: call `budget set` with
  `--amount abc`; assert `rc != 0`, stderr is non-empty, and the budgets
  file was NOT created (no partial write, mirroring the existing
  `test_invalid_input.py` pattern for `add`).

### `tests/test_report_budgets.py` (new)

Small local helpers `_add_expense(csv_path, date, amount, category)` and
`_set_budget(budgets_path, category, amount)` wrapping `main([...])` calls
(same idea as the `_add` helper already in `tests/test_report.py`).

- `test_report_marks_over_budget_category`: add two January groceries
  expenses (150.00 + 50.00 = 200.00 total), set a groceries budget of 100;
  call
  `main(["report", "--data-file", str(csv_path), "--budgets-file", str(budgets_path), "--month", "2024-01"])`;
  assert `rc == 0` and stdout contains exactly
  `groceries: 200.00 / 100.00 OVER`.
- `test_report_under_budget_has_no_over_marker`: add one January transport
  expense of 40.00, set a transport budget of 100; call `report` the same
  way; assert stdout contains `transport: 40.00 / 100.00` and does **not**
  contain the substring `OVER` anywhere in the output.
- `test_report_without_budgets_omits_budget_section`: add an expense but
  point `--budgets-file` at a path that was never written to (no budgets
  set); call `report`; assert stdout does not contain `Budgets:`.

These five plus five in `test_budget.py` give: budget set, overwrite, list,
an over-budget report, and an under-budget report — all explicitly required
by the "Done means" criteria, plus two extra edge cases (empty list,
invalid amount, no-budgets report) that don't hurt and follow the existing
test file's defensive style.

## Verification steps (run from repo root)

```bash
uv run --with pytest pytest -q
uv run python -m spendlog budget set --category groceries --amount 200
uv run python -m spendlog budget set --category transport --amount 50
uv run python -m spendlog budget list
uv run python -m spendlog add --date 2024-03-01 --amount 60 --category transport --note taxi
uv run python -m spendlog report --month 2024-03
uv run python -m spendlog budget set --category groceries --amount abc; echo "exit=$?"
```

Confirm:
- `pytest -q` passes (all existing tests still green, plus all new budget
  tests).
- `budget list` prints both categories with their amounts.
- `report --month 2024-03` prints the normal per-category/Total section
  unchanged, then a `Budgets:` section showing `transport: 60.00 / 50.00 OVER`
  and `groceries: 0.00 / 200.00` (no expenses that month, so spent is 0).
- The invalid-amount `budget set` run prints an error to stderr and
  `echo "exit=$?"` shows a non-zero code, and does not create/corrupt
  `data/budgets.csv`.
- Delete any `data/expenses.csv` / `data/budgets.csv` created by this
  manual verification before finishing (or confirm `.gitignore` covers
  both so `git status` shows nothing new to commit).

## Out of scope (explicitly do not build)

- Per-month budgets — one budget per category applies to every month.
- Currencies / currency symbols.
- Editing or deleting expenses or budgets (no `budget remove`, no
  `expense edit`, etc. — `budget set` overwriting is the only mutation).
- Any GUI or web layer.
