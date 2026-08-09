from spendlog.cli import main


def _budget_set(budgets_path, category, amount):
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


def test_budget_set_creates_file_with_header_and_row(tmp_path, capsys):
    budgets_path = tmp_path / "budgets.csv"

    rc = _budget_set(budgets_path, "groceries", "200")

    assert rc == 0
    assert budgets_path.exists()
    lines = budgets_path.read_text(encoding="utf-8").splitlines()
    assert lines == ["category,amount", "groceries,200.00"]


def test_budget_set_overwrites_existing_category(tmp_path, capsys):
    budgets_path = tmp_path / "budgets.csv"

    _budget_set(budgets_path, "groceries", "200")
    _budget_set(budgets_path, "groceries", "150")

    lines = budgets_path.read_text(encoding="utf-8").splitlines()
    assert lines == ["category,amount", "groceries,150.00"]


def test_budget_list_prints_all_budgets(tmp_path, capsys):
    budgets_path = tmp_path / "budgets.csv"
    _budget_set(budgets_path, "groceries", "200")
    _budget_set(budgets_path, "transport", "100")

    capsys.readouterr()
    rc = main(["budget", "list", "--budgets-file", str(budgets_path)])

    assert rc == 0
    out = capsys.readouterr().out
    assert "groceries: 200.00" in out
    assert "transport: 100.00" in out


def test_budget_list_empty_prints_message(tmp_path, capsys):
    budgets_path = tmp_path / "budgets.csv"

    rc = main(["budget", "list", "--budgets-file", str(budgets_path)])

    assert rc == 0
    out = capsys.readouterr().out
    assert "No budgets found." in out


def test_budget_set_invalid_amount_exits_nonzero(tmp_path, capsys):
    budgets_path = tmp_path / "budgets.csv"

    rc = _budget_set(budgets_path, "groceries", "abc")

    assert rc != 0
    err = capsys.readouterr().err
    assert err.strip() != ""
    assert not budgets_path.exists()
