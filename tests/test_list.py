from spendlog.cli import main


def _add(csv_path, date, amount, category, note=""):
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
            "--note",
            note,
        ]
    )


def test_list_category_filter(tmp_path, capsys):
    csv_path = tmp_path / "expenses.csv"
    _add(csv_path, "2024-01-01", "10.00", "food", "lunch")
    _add(csv_path, "2024-01-02", "20.00", "transport", "bus")
    _add(csv_path, "2024-01-03", "15.00", "food", "dinner")

    capsys.readouterr()
    rc = main(["list", "--data-file", str(csv_path), "--category", "food"])

    assert rc == 0
    out = capsys.readouterr().out
    assert "food" in out
    assert "lunch" in out
    assert "dinner" in out
    assert "transport" not in out
    assert "bus" not in out


def test_list_month_filter(tmp_path, capsys):
    csv_path = tmp_path / "expenses.csv"
    _add(csv_path, "2024-01-05", "10.00", "food", "lunch")
    _add(csv_path, "2024-02-05", "20.00", "food", "dinner")

    capsys.readouterr()
    rc = main(["list", "--data-file", str(csv_path), "--month", "2024-01"])

    assert rc == 0
    out = capsys.readouterr().out
    assert "2024-01-05" in out
    assert "2024-02-05" not in out
