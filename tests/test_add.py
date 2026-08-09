import csv

from spendlog.cli import main


def test_add_creates_file_with_header_and_row(tmp_path):
    csv_path = tmp_path / "expenses.csv"

    rc = main(
        [
            "add",
            "--data-file",
            str(csv_path),
            "--date",
            "2024-01-15",
            "--amount",
            "12.50",
            "--category",
            "groceries",
            "--note",
            "milk",
        ]
    )

    assert rc == 0
    assert csv_path.exists()

    with csv_path.open(newline="", encoding="utf-8") as f:
        rows = list(csv.reader(f))

    assert rows[0] == ["date", "amount", "category", "note"]
    assert rows[1] == ["2024-01-15", "12.50", "groceries", "milk"]
    assert len(rows) == 2


def test_add_appends_second_row(tmp_path):
    csv_path = tmp_path / "expenses.csv"

    main(
        [
            "add",
            "--data-file",
            str(csv_path),
            "--date",
            "2024-01-15",
            "--amount",
            "12.50",
            "--category",
            "groceries",
            "--note",
            "milk",
        ]
    )
    rc = main(
        [
            "add",
            "--data-file",
            str(csv_path),
            "--date",
            "2024-01-20",
            "--amount",
            "5.00",
            "--category",
            "transport",
            "--note",
            "bus",
        ]
    )

    assert rc == 0

    with csv_path.open(newline="", encoding="utf-8") as f:
        rows = list(csv.reader(f))

    assert len(rows) == 3
    assert rows[1] == ["2024-01-15", "12.50", "groceries", "milk"]
    assert rows[2] == ["2024-01-20", "5.00", "transport", "bus"]
