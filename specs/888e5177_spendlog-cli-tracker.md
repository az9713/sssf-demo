# Plan: `spendlog` CLI expense tracker

## Goal

A new Python package `spendlog`, runnable as `uv run python -m spendlog <command>`,
with subcommands `add`, `list`, `report`, backed by a CSV file at `data/expenses.csv`.
Repo currently has no Python packaging at all (no `pyproject.toml`, no `src/`,
no `tests/`) — this is a from-scratch build.

## Files to create

```
pyproject.toml
src/spendlog/__init__.py
src/spendlog/__main__.py
src/spendlog/cli.py
src/spendlog/storage.py
tests/test_add.py
tests/test_list.py
tests/test_report.py
tests/test_invalid_input.py
data/.gitkeep          (so data/ exists; expenses.csv is created at runtime)
```

Do not create `data/expenses.csv` at build time — `add` must create it lazily
(with header) on first use. Tests must not depend on repo-root `data/expenses.csv`
existing or being writable; each test should point the CLI at a temp file (see
"Testability" below) so tests never touch the real `data/` directory and can run
in parallel / repeatedly without leaking state.

## pyproject.toml

Root-level file with:

- `[project]`: name `spendlog`, version `0.1.0`, `requires-python = ">=3.10"`,
  no third-party runtime dependencies (stdlib `argparse` + `csv` is enough).
- `[build-system]`: `hatchling` (or `setuptools>=68`) as backend — pick hatchling,
  it's the simplest for a single-package src layout with uv.
- `[tool.hatch.build.targets.wheel]` with `packages = ["src/spendlog"]` (src layout).
- `[tool.pytest.ini_options]`: `testpaths = ["tests"]`, and enough `pythonpath`
  config that `import spendlog` resolves without an editable install — set
  `pythonpath = ["src"]` under `[tool.pytest.ini_options]` (pytest >= 7 supports
  this natively, no plugin needed). This is what makes
  `uv run --with pytest pytest -q` work from repo root with zero extra setup:
  uv will build/sync the project (installing `spendlog` itself since it's the
  root project) AND pytest's `pythonpath` ini option adds `src/` to `sys.path`
  as a second safety net.
- Confirm `[project.scripts]` is NOT required by the spec (invocation is
  `python -m spendlog`, not a console script) — skip it to stay in scope, but
  it's harmless to add `spendlog = "spendlog.cli:main"` too if trivial. Not required.

## Package design

### `src/spendlog/storage.py`

- `EXPENSES_HEADER = ["date", "amount", "category", "note"]`
- `default_csv_path() -> Path`: returns `Path("data/expenses.csv")` relative to
  the current working directory (repo-root-relative, matching the spec's
  `data/expenses.csv`). Callers (tests) override the path explicitly rather than
  relying on cwd tricks — see `cli.py` design below for how the path is threaded
  through instead of hardcoded, to keep tests hermetic.
- `parse_date(value: str) -> str`: validates `YYYY-MM-DD` via
  `datetime.strptime(value, "%Y-%m-%d")`; raises `ValueError` with a clear
  message on failure; returns the normalized string.
- `parse_amount(value: str) -> float`: parses via `float(value)`; raises
  `ValueError` if it's not a valid number OR if <= 0 (an expense amount of 0 or
  negative is invalid — treat as invalid input per spec's "invalid amounts...
  exit non-zero"). Returns the float.
- `parse_month(value: str) -> str`: validates `YYYY-MM` via
  `datetime.strptime(value, "%Y-%m")`; raises `ValueError` on failure.
- `ensure_csv(path: Path) -> None`: creates parent dirs and writes header row
  if the file doesn't exist yet.
- `append_expense(path: Path, date: str, amount: float, category: str, note: str) -> None`:
  calls `ensure_csv`, then appends one row via `csv.writer`.
- `read_expenses(path: Path) -> list[dict]`: returns `[]` if file doesn't exist;
  otherwise reads via `csv.DictReader`, converting `amount` back to `float` for
  each row.

### `src/spendlog/cli.py`

- `build_parser() -> argparse.ArgumentParser`: top-level parser with
  subparsers `add`, `list`, `report`. Add a hidden/optional `--data-file`
  (or `--csv`) argument at the top level (or per-subcommand) with default
  `data/expenses.csv`, so tests can pass an isolated temp path instead of
  mutating the real `data/` dir. This satisfies "Done means... appends to
  data/expenses.csv" as the default while keeping tests hermetic — document
  this flag as an internal/test seam, not a spec deliverable.
  - `add`: required positional or flags — spec says "add appends an expense
    (date, amount, category, note)" — use flags for clarity and easy testing:
    `--date`, `--amount`, `--category`, `--note` (note defaults to `""` if
    omitted; require date/amount/category).
  - `list`: optional `--category`, optional `--month` (YYYY-MM).
  - `report`: required `--month` (YYYY-MM); argparse `required=True`.
- `cmd_add(args) -> int`: validates date/amount via `storage.parse_date` /
  `storage.parse_amount`; on `ValueError`, print `f"error: {e}"` to `sys.stderr`
  and return `1`. On success, call `append_expense` and print a short
  confirmation to stdout (e.g. `Added expense: 2024-01-15 12.50 groceries ...`).
  Return `0`.
- `cmd_list(args) -> int`: read all expenses via `read_expenses`; if
  `--category` given, filter by exact match (case-sensitive is fine, document
  it); if `--month` given, validate it with `parse_month` (invalid month ->
  stderr + return 1) then filter rows whose `date` starts with that month
  string. Print each remaining row in a simple readable format, one per line
  (e.g. `date  amount  category  note`), or "No expenses found." if empty.
  Return `0`.
- `cmd_report(args) -> int`: validate `--month` via `parse_month` (invalid ->
  stderr + return 1); filter expenses to that month; sum `amount` grouped by
  `category`; print each category and its total (sorted by category name for
  deterministic test output), plus a final `Total: <sum>` line. Return `0`.
- `main(argv: list[str] | None = None) -> int`: parses args, dispatches to the
  right `cmd_*`, catches nothing beyond what the `cmd_*` functions already
  handle (they return int codes, not raise). Returns the int.

### `src/spendlog/__main__.py`

```python
import sys
from spendlog.cli import main

if __name__ == "__main__":
    sys.exit(main())
```

### `src/spendlog/__init__.py`

Minimal — can just have a `__version__ = "0.1.0"` or be empty.

## Testability approach (important)

`main(argv)` must accept an argv list (not read `sys.argv` implicitly) so tests
call `main(["add", "--data-file", str(tmp_csv), "--date", "2024-01-01", ...])`
and assert on the return code plus captured stdout/stderr (via
`capsys` fixture) and the CSV file contents. This avoids tests ever touching
the real `data/expenses.csv`, keeps them isolated/repeatable, and avoids
needing to `cd` or mock cwd.

Add a `--data-file PATH` option (default `data/expenses.csv`) recognized by
all three subcommands (simplest: define it on the top-level parser before the
subparsers, or repeat it identically on each subparser — repeating on each
subparser is more robust with argparse subparsers, since top-level optionals
placed after the subcommand name won't be found unless defined per-subparser).
Recommend: add `--data-file` to each of the three subparsers individually.

## data/ directory

Create `data/.gitkeep` (empty file) so the `data/` directory exists in the repo
and `git status` shows intent, without committing a generated `expenses.csv`.
Add `data/expenses.csv` to `.gitignore` if not already covered, so a real run
of `add` (outside tests) doesn't get committed. Check `.gitignore` — currently
it does not ignore `data/`; append a line `data/expenses.csv` (or `data/*.csv`)
to `.gitignore`.

## Tests (`tests/`)

Use `pytest` + `tmp_path` fixture for isolation. Each test builds its own
`tmp_path / "expenses.csv"` and passes `--data-file` explicitly.

- `tests/test_add.py`
  - `test_add_creates_file_with_header_and_row`: call
    `main(["add", "--data-file", str(csv_path), "--date", "2024-01-15",
    "--amount", "12.50", "--category", "groceries", "--note", "milk"])`,
    assert return code `0`, assert file exists, assert header row + one data
    row via `csv.reader`, assert values match.
  - `test_add_appends_second_row`: call add twice with the same `--data-file`,
    assert file has header + 2 rows.
- `tests/test_list.py`
  - `test_list_category_filter`: seed 3 expenses across 2 categories via
    `main(["add", ...])` three times, then call
    `main(["list", "--data-file", ..., "--category", "food"])`, capture stdout
    via `capsys`, assert only matching rows/category text appear and the
    other category does not.
  - `test_list_month_filter`: seed expenses in two different months, call
    `main(["list", "--data-file", ..., "--month", "2024-01"])`, assert only
    January rows appear in stdout.
  - (optional bonus, not required) combined filter test — skip to stay minimal
    unless trivial.
- `tests/test_report.py`
  - `test_report_totals_per_category`: seed e.g. groceries 10.00, groceries
    5.00, transport 20.00, all in `2024-01`, plus one expense in `2024-02` that
    must be excluded. Call `main(["report", "--data-file", ..., "--month",
    "2024-01"])`, capture stdout, assert it contains `groceries` with total
    `15.0` (or `15.00` — decide one formatting and assert exactly that) and
    `transport` with `20.0`, and does not include the February expense's
    category/amount.
- `tests/test_invalid_input.py`
  - `test_add_invalid_date_exits_nonzero`: call `main(["add", "--data-file",
    ..., "--date", "not-a-date", "--amount", "10", "--category", "x"])`,
    assert return code is non-zero (`!= 0`), assert stderr (via `capsys`) is
    non-empty / contains an error message, and assert the CSV file was NOT
    created (or has no data rows) — i.e. no partial write on failure.
  - `test_add_invalid_amount_exits_nonzero`: same shape with
    `--amount "abc"` (and/or a negative amount like `-5`), assert non-zero
    exit and stderr message.

Pick exact stdout formatting for `list`/`report` now (in `cli.py`) and assert
against it precisely in tests — don't leave it ambiguous. Suggested format:

- `list` row: `f"{date}  {amount:.2f}  {category}  {note}"`
- `report` line: `f"{category}: {total:.2f}"`, final line `f"Total: {grand_total:.2f}"`

## Verification steps (run from repo root)

```bash
uv run --with pytest pytest -q
uv run python -m spendlog add --date 2024-01-15 --amount 12.50 --category groceries --note "milk"
uv run python -m spendlog list --category groceries
uv run python -m spendlog list --month 2024-01
uv run python -m spendlog report --month 2024-01
uv run python -m spendlog add --date bad-date --amount 12.50 --category groceries; echo "exit=$?"
```

Confirm:
- `pytest -q` passes (all new tests green, no warnings about missing
  `pythonpath`/import errors).
- The manual `add`/`list`/`report` runs above create and read
  `data/expenses.csv` in the repo root correctly.
- The invalid-date manual run prints an error to stderr and `echo "exit=$?"`
  shows a non-zero code.
- `git status` shows `data/expenses.csv` as untracked-but-ignored (or ignored
  entirely) if `.gitignore` was updated — don't commit the generated CSV from
  manual testing; delete it before finishing if it was created in repo root,
  or rely on `.gitignore`.

## Out of scope (explicitly do not build)

- Currency symbols/multi-currency support.
- Budgets or spending limits.
- Editing or deleting existing entries (no `edit`/`delete`/`remove` subcommand).
- Config files (no `.spendlogrc`, no env-var-driven defaults beyond the
  `--data-file` test seam described above).
- Any GUI or web layer.

## Notes / decisions the builder should not re-litigate

- Amount validation rejects zero and negative values as invalid (spec says
  "invalid amounts... exit non-zero"; treating non-positive as invalid is the
  most defensible reading of "invalid amount" for an expense tracker).
- `list`/`report` output formatting is fixed above — write it once in
  `cli.py`, then write tests that assert that exact format, rather than
  guessing formatting after tests are written.
- Use `argparse` from stdlib only; no `click`/`typer` dependency, keeping
  `pyproject.toml` dependency-free.
- `--data-file` is a testability seam, not a user-facing spec requirement —
  keep it, but don't advertise it beyond `--help` text; the spec's default
  behavior (`data/expenses.csv` in the cwd) must still work with zero flags.
