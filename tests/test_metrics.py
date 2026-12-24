import pytest

from adoption_metrics_snapshot.metrics import (
    MetricsError,
    badge,
    build_rows,
    load_stars,
    month_range,
    sparkline,
)


def test_month_range_crosses_year_boundary():
    assert month_range(["2025-11", "2026-02"]) == ["2025-11", "2025-12", "2026-01", "2026-02"]


def test_growth_spans_missing_months_and_is_measured_from_last_value():
    series = {"downloads": {"2026-01": 100, "2026-03": 150}}
    rows = build_rows(series, None)
    assert [r.month for r in rows] == ["2026-01", "2026-02", "2026-03"]
    assert rows[1].downloads is None
    assert rows[2].downloads_growth == 50.0


def test_stars_delta_spans_gaps():
    series = {"stars": {"2026-01": 10, "2026-03": 25}}
    rows = build_rows(series, None)
    assert rows[1].stars_delta is None
    assert rows[2].stars_delta == 15


def test_negative_growth_is_reported_with_sign():
    series = {"downloads": {"2026-01": 200, "2026-02": 150}}
    assert build_rows(series, None)[1].downloads_growth == -25.0


def test_through_limits_months():
    series = {"downloads": {"2026-01": 1, "2026-06": 2}}
    assert [r.month for r in build_rows(series, "2026-03")] == ["2026-01", "2026-02", "2026-03"]


def test_stars_keep_last_snapshot_of_each_month(tmp_path):
    data = [
        {"date": "2026-01-02", "stars": 5},
        {"date": "2026-01-30", "stars": 9},
        {"date": "2026-01-15", "stars": 7},
    ]
    assert load_stars(data) == {"2026-01": 9}


@pytest.mark.parametrize(
    "bad",
    [
        {"not": "a list"},
        [{"date": "2026-02-30", "stars": 1}],
        [{"date": "2026-01-01", "stars": -1}],
        [{"date": "2026-01-01", "stars": True}],
        [{"stars": 1}],
    ],
)
def test_invalid_stars_are_rejected(bad):
    with pytest.raises(MetricsError):
        load_stars(bad)


def test_sparkline_marks_missing_and_handles_flat_series():
    assert sparkline([1, None, 3]).startswith("▁ ")
    assert sparkline([5, 5, 5]) == "▅▅▅"
    assert sparkline([None, None]) == ""


def test_badge_formats_thousands_and_handles_no_data():
    assert badge(build_rows({"downloads": {"2026-01": 999}}, None))["message"] == "999"
    assert badge(build_rows({"downloads": {"2026-01": 2010}}, None))["message"] == "2.0k"
    assert badge(build_rows({"stars": {"2026-01": 3}}, None))["message"] == "no data"
