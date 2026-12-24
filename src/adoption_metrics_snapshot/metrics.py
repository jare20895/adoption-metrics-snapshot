"""Load exported adoption series, align them by month, and compute growth. Standard library only."""

from __future__ import annotations

import csv
import json
import re
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Any

MONTH = re.compile(r"^(\d{4})-(\d{2})$")
SPARK = "▁▂▃▄▅▆▇█"


class MetricsError(ValueError):
    pass


@dataclass(frozen=True)
class Row:
    month: str
    downloads: int | None
    stars: int | None
    dependents: int | None
    downloads_growth: float | None
    stars_delta: int | None
    dependents_delta: int | None


def _month(value: str, where: str) -> str:
    m = MONTH.match(value.strip())
    if not m or not 1 <= int(m.group(2)) <= 12:
        raise MetricsError(f'{where}: "{value}" is not a YYYY-MM month')
    return f"{m.group(1)}-{m.group(2)}"


def _count(value: str, where: str) -> int:
    try:
        number = int(value.strip())
    except ValueError as exc:
        raise MetricsError(f'{where}: "{value}" is not a whole number') from exc
    if number < 0:
        raise MetricsError(f"{where}: counts cannot be negative")
    return number


def _csv_series(path: Path, column: str) -> dict[str, int]:
    try:
        with path.open(encoding="utf-8", newline="") as handle:
            reader = csv.DictReader(handle)
            if not reader.fieldnames or "month" not in reader.fieldnames or column not in reader.fieldnames:
                raise MetricsError(f"{path}: expected columns month,{column}")
            series: dict[str, int] = {}
            for number, record in enumerate(reader, start=2):
                where = f"{path}:{number}"
                month = _month(record["month"] or "", where)
                if month in series:
                    raise MetricsError(f"{where}: duplicate month {month}")
                series[month] = _count(record[column] or "", where)
            return series
    except (OSError, UnicodeDecodeError, csv.Error) as exc:
        raise MetricsError(f"{path}: cannot read CSV ({exc})") from exc


def load_stars(data: Any, where: str = "stars") -> dict[str, int]:
    """Stars are cumulative snapshots; each month takes its last snapshot."""
    if not isinstance(data, list):
        raise MetricsError(f"{where} must be a JSON list of {{date, stars}} snapshots")
    latest: dict[str, tuple[date, int]] = {}
    for index, item in enumerate(data):
        if not isinstance(item, dict) or not isinstance(item.get("date"), str):
            raise MetricsError(f"{where}[{index}] needs a string date")
        try:
            day = date.fromisoformat(item["date"])
        except ValueError as exc:
            raise MetricsError(f'{where}[{index}].date "{item["date"]}" is not YYYY-MM-DD') from exc
        stars = item.get("stars")
        if not isinstance(stars, int) or isinstance(stars, bool) or stars < 0:
            raise MetricsError(f"{where}[{index}].stars must be a non-negative integer")
        key = f"{day.year:04d}-{day.month:02d}"
        if key not in latest or day >= latest[key][0]:
            latest[key] = (day, stars)
    return {month: stars for month, (_, stars) in latest.items()}


def load_inputs(downloads: Path | None, stars: Path | None, dependents: Path | None) -> dict[str, dict[str, int]]:
    series: dict[str, dict[str, int]] = {}
    if downloads:
        series["downloads"] = _csv_series(downloads, "downloads")
    if dependents:
        series["dependents"] = _csv_series(dependents, "dependents")
    if stars:
        try:
            series["stars"] = load_stars(json.loads(stars.read_text(encoding="utf-8")), str(stars))
        except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise MetricsError(f"{stars}: cannot read JSON ({exc})") from exc
    if not series:
        raise MetricsError("provide at least one input: --downloads, --stars, or --dependents")
    return series


def month_range(months: list[str]) -> list[str]:
    first, last = min(months), max(months)
    y, m = map(int, first.split("-"))
    out: list[str] = []
    while f"{y:04d}-{m:02d}" <= last:
        out.append(f"{y:04d}-{m:02d}")
        m += 1
        if m == 13:
            y, m = y + 1, 1
    return out


def build_rows(series: dict[str, dict[str, int]], through: str | None) -> list[Row]:
    months = month_range([month for values in series.values() for month in values])
    if through:
        months = [m for m in months if m <= through]
    rows: list[Row] = []
    # The last known value per series; a month with no value does not reset it, so growth spans gaps.
    last_known: dict[str, int] = {}
    for month in months:
        current = {name: values.get(month) for name, values in series.items()}
        change: dict[str, int | None] = {}
        for name, value in current.items():
            before = last_known.get(name)
            change[name] = value - before if value is not None and before is not None else None
            if value is not None:
                last_known[name] = value
        rows.append(
            Row(
                month=month,
                downloads=current.get("downloads"),
                stars=current.get("stars"),
                dependents=current.get("dependents"),
                downloads_growth=None,
                stars_delta=change.get("stars"),
                dependents_delta=change.get("dependents"),
            )
        )
    return _with_growth(rows, series)


def _with_growth(rows: list[Row], series: dict[str, dict[str, int]]) -> list[Row]:
    """Set downloads_growth as a percent of the previous known downloads value."""
    out: list[Row] = []
    previous: int | None = None
    for row in rows:
        growth = None
        if row.downloads is not None and previous:
            growth = round((row.downloads - previous) / previous * 100, 1)
        if row.downloads is not None:
            previous = row.downloads
        out.append(
            Row(row.month, row.downloads, row.stars, row.dependents, growth, row.stars_delta, row.dependents_delta)
        )
    return out


def sparkline(values: list[int | None]) -> str:
    present = [v for v in values if v is not None]
    if not present:
        return ""
    low, high = min(present), max(present)
    span = high - low
    out = []
    for v in values:
        if v is None:
            out.append(" ")
        elif span == 0:
            out.append(SPARK[len(SPARK) // 2])
        else:
            out.append(SPARK[round((v - low) / span * (len(SPARK) - 1))])
    return "".join(out)


def gaps(rows: list[Row], name: str) -> list[str]:
    return [r.month for r in rows if getattr(r, name) is None]


def badge(rows: list[Row]) -> dict[str, Any]:
    latest = next((r for r in reversed(rows) if r.downloads is not None), None)
    if latest is None:
        return {"schemaVersion": 1, "label": "downloads/month", "message": "no data", "color": "lightgrey"}
    value = latest.downloads
    message = f"{value / 1000:.1f}k" if value >= 1000 else str(value)
    return {"schemaVersion": 1, "label": "downloads/month", "message": message, "color": "blue"}
