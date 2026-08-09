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


def test_report_totals_per_category(tmp_path, capsys):
    csv_path = tmp_path / "expenses.csv"
    _add(csv_path, "2024-01-01", "10.00", "groceries")
    _add(csv_path, "2024-01-15", "5.00", "groceries")
    _add(csv_path, "2024-01-20", "20.00", "transport")
    _add(csv_path, "2024-02-01", "99.00", "entertainment")

    capsys.readouterr()
    rc = main(["report", "--data-file", str(csv_path), "--month", "2024-01"])

    assert rc == 0
    out = capsys.readouterr().out
    assert "groceries: 15.00" in out
    assert "transport: 20.00" in out
    assert "entertainment" not in out
    assert "99.00" not in out
    assert "Total: 35.00" in out
