from spendlog.cli import main


def test_add_invalid_date_exits_nonzero(tmp_path, capsys):
    csv_path = tmp_path / "expenses.csv"

    rc = main(
        [
            "add",
            "--data-file",
            str(csv_path),
            "--date",
            "not-a-date",
            "--amount",
            "10",
            "--category",
            "x",
        ]
    )

    assert rc != 0
    err = capsys.readouterr().err
    assert err.strip() != ""
    assert not csv_path.exists()


def test_add_invalid_amount_exits_nonzero(tmp_path, capsys):
    csv_path = tmp_path / "expenses.csv"

    rc = main(
        [
            "add",
            "--data-file",
            str(csv_path),
            "--date",
            "2024-01-01",
            "--amount",
            "abc",
            "--category",
            "x",
        ]
    )

    assert rc != 0
    err = capsys.readouterr().err
    assert err.strip() != ""
    assert not csv_path.exists()


def test_add_negative_amount_exits_nonzero(tmp_path, capsys):
    csv_path = tmp_path / "expenses.csv"

    rc = main(
        [
            "add",
            "--data-file",
            str(csv_path),
            "--date",
            "2024-01-01",
            "--amount",
            "-5",
            "--category",
            "x",
        ]
    )

    assert rc != 0
    err = capsys.readouterr().err
    assert err.strip() != ""
    assert not csv_path.exists()
