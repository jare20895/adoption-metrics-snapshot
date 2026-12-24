"""Command-line entry point."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import __version__
from .metrics import MetricsError, badge, build_rows, gaps, load_inputs, sparkline

EXIT_OK = 0
EXIT_GAPS = 1
EXIT_INVALID = 2


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="adoption-metrics-snapshot",
        description="Combine exported downloads, stars, and dependents into a monthly adoption report.",
    )
    parser.add_argument("--downloads", type=Path, help="CSV with columns month,downloads")
    parser.add_argument("--stars", type=Path, help="JSON list of {date, stars} cumulative snapshots")
    parser.add_argument("--dependents", type=Path, help="CSV with columns month,dependents")
    parser.add_argument("--through", metavar="YYYY-MM", help="report months up to and including this one")
    parser.add_argument("--format", choices=("md", "json"), default="md")
    parser.add_argument("--out", type=Path, help="write the report to a file instead of stdout")
    parser.add_argument("--badge", type=Path, help="also write a shields.io endpoint JSON for the latest downloads")
    parser.add_argument(
        "--fail-on-gaps", action="store_true", help="exit 1 when any input is missing a month inside the reported range"
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        series = load_inputs(args.downloads, args.stars, args.dependents)
        rows = build_rows(series, args.through)
    except MetricsError as exc:
        print(f"adoption-metrics-snapshot: {exc}", file=sys.stderr)
        return EXIT_INVALID
    if not rows:
        print("adoption-metrics-snapshot: no months to report", file=sys.stderr)
        return EXIT_INVALID

    gap_map = {name: gaps(rows, name) for name in ("downloads", "stars", "dependents") if name in series}
    if args.format == "json":
        payload = {
            "tool": "adoption-metrics-snapshot",
            "version": __version__,
            "months": [
                {
                    "month": r.month,
                    "downloads": r.downloads,
                    "stars": r.stars,
                    "dependents": r.dependents,
                    "downloads_growth_pct": r.downloads_growth,
                    "stars_delta": r.stars_delta,
                    "dependents_delta": r.dependents_delta,
                }
                for r in rows
            ],
            "gaps": gap_map,
        }
        report = json.dumps(payload, indent=2, ensure_ascii=False, sort_keys=True) + "\n"
    else:

        def cell(value: int | None) -> str:
            return "—" if value is None else f"{value:,}"

        def delta(value: int | None) -> str:
            return "—" if value is None else f"{value:+,}"

        lines = [
            "# Project Adoption Snapshot",
            "",
            f"- Months: {rows[0].month} to {rows[-1].month} ({len(rows)})",
            f"- Downloads trend: `{sparkline([r.downloads for r in rows])}`",
            f"- Stars trend: `{sparkline([r.stars for r in rows])}`",
            f"- Dependents trend: `{sparkline([r.dependents for r in rows])}`",
            "",
            "| Month | Downloads | Growth % | Stars | Stars Δ | Dependents | Dependents Δ |",
            "| --- | ---: | ---: | ---: | ---: | ---: | ---: |",
        ]
        for r in rows:
            growth = "—" if r.downloads_growth is None else f"{r.downloads_growth:+.1f}%"
            lines.append(
                f"| {r.month} | {cell(r.downloads)} | {growth} | {cell(r.stars)} | "
                f"{delta(r.stars_delta)} | {cell(r.dependents)} | {delta(r.dependents_delta)} |"
            )
        lines += ["", "Missing months (—) are not filled in; growth is measured from the last month with a value.", ""]
        for name, months in gap_map.items():
            lines.append(f"- {name} gaps: {', '.join(months) if months else 'none'}")
        lines += [
            "",
            "_Reads exported files only; never posts, closes, labels, or changes anything on a hosting platform._",
            "",
        ]
        report = "\n".join(lines)

    if args.out:
        args.out.write_text(report, encoding="utf-8")
    else:
        sys.stdout.write(report)
    if args.badge:
        args.badge.write_text(json.dumps(badge(rows), indent=2, sort_keys=True) + "\n", encoding="utf-8")
    if args.fail_on_gaps and any(gap_map.values()):
        return EXIT_GAPS
    return EXIT_OK


if __name__ == "__main__":
    raise SystemExit(main())
