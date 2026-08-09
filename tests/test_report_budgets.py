from spendlog.cli import main


def _add_expense(csv_path, date, amount, category):
    return main(
        [
            "add",
            "--data-file",
            str(csv_path),
            "--date",
            date,
            "--amount",
            amount,
            "--category",
            category,
        ]
    )


def _set_budget(budgets_path, category, amount):
    return main(
        [
            "budget",
            "set",
            "--budgets-file",
            str(budgets_path),
            "--category",
            category,
            "--amount",
            amount,
        ]
    )


def test_report_marks_over_budget_category(tmp_path, capsys):
    csv_path = tmp_path / "expenses.csv"
    budgets_path = tmp_path / "budgets.csv"

    _add_expense(csv_path, "2024-01-01", "150.00", "groceries")
    _add_expense(csv_path, "2024-01-15", "50.00", "groceries")
    _set_budget(budgets_path, "groceries", "100")

    capsys.readouterr()
    rc = main(
        [
            "report",
            "--data-file",
            str(csv_path),
            "--budgets-file",
            str(budgets_path),
            "--month",
            "2024-01",
        ]
    )

    assert rc == 0
    out = capsys.readouterr().out
    assert "groceries: 200.00 / 100.00 OVER" in out


def test_report_under_budget_has_no_over_marker(tmp_path, capsys):
    csv_path = tmp_path / "expenses.csv"
    budgets_path = tmp_path / "budgets.csv"

    _add_expense(csv_path, "2024-01-05", "40.00", "transport")
    _set_budget(budgets_path, "transport", "100")

    capsys.readouterr()
    rc = main(
        [
            "report",
            "--data-file",
            str(csv_path),
            "--budgets-file",
            str(budgets_path),
            "--month",
            "2024-01",
        ]
    )

    assert rc == 0
    out = capsys.readouterr().out
    assert "transport: 40.00 / 100.00" in out
    assert "OVER" not in out


def test_report_without_budgets_omits_budget_section(tmp_path, capsys):
    csv_path = tmp_path / "expenses.csv"
    budgets_path = tmp_path / "budgets.csv"

    _add_expense(csv_path, "2024-01-05", "40.00", "transport")

    capsys.readouterr()
    rc = main(
        [
            "report",
            "--data-file",
            str(csv_path),
            "--budgets-file",
            str(budgets_path),
            "--month",
            "2024-01",
        ]
    )

    assert rc == 0
    out = capsys.readouterr().out
    assert "Budgets:" not in out
