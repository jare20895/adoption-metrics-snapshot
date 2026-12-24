import json

from adoption_metrics_snapshot.cli import main


def test_full_report_with_all_inputs(examples, capsys):
    assert (
        main(
            [
                "--downloads",
                str(examples / "downloads.csv"),
                "--stars",
                str(examples / "stars.json"),
                "--dependents",
                str(examples / "dependents.csv"),
                "--format",
                "json",
            ]
        )
        == 0
    )
    data = json.loads(capsys.readouterr().out)
    months = {m["month"]: m for m in data["months"]}
    assert months["2026-02"]["downloads_growth_pct"] == 22.6
    assert months["2026-04"]["downloads"] is None
    assert data["gaps"]["downloads"] == ["2026-04"]
    assert data["gaps"]["stars"] == ["2026-05"]


def test_fail_on_gaps_returns_one(examples, capsys):
    assert main(["--downloads", str(examples / "downloads.csv"), "--fail-on-gaps"]) == 1
    capsys.readouterr()


def test_no_inputs_exits_two(capsys):
    assert main([]) == 2
    assert "provide at least one input" in capsys.readouterr().err


def test_bad_csv_header_exits_two(tmp_path, capsys):
    bad = tmp_path / "d.csv"
    bad.write_text("day,count\n2026-01,5\n", encoding="utf-8")
    assert main(["--downloads", str(bad)]) == 2
    assert "expected columns month,downloads" in capsys.readouterr().err


def test_duplicate_month_exits_two(tmp_path, capsys):
    bad = tmp_path / "d.csv"
    bad.write_text("month,downloads\n2026-01,5\n2026-01,6\n", encoding="utf-8")
    assert main(["--downloads", str(bad)]) == 2


def test_badge_file_is_written(examples, tmp_path, capsys):
    badge = tmp_path / "badge.json"
    assert main(["--downloads", str(examples / "downloads.csv"), "--badge", str(badge)]) == 0
    capsys.readouterr()
    assert json.loads(badge.read_text(encoding="utf-8"))["message"] == "2.0k"


def test_output_is_deterministic(examples, tmp_path):
    first, second = tmp_path / "a.md", tmp_path / "b.md"
    args = ["--downloads", str(examples / "downloads.csv"), "--stars", str(examples / "stars.json")]
    main(args + ["--out", str(first)])
    main(args + ["--out", str(second)])
    assert first.read_text() == second.read_text()
