# adoption-metrics-snapshot

`adoption-metrics-snapshot` is a standard-library Python CLI that combines three exported series for an open-source project (monthly downloads, cumulative star counts, and dependent counts) into one monthly report. It shows the values, month-over-month growth, and a sparkline per series, and it writes a shields.io endpoint JSON for a badge. Months with no value are shown as gaps, and growth is measured from the last month that has one.

## Safe Public Boundary

Reads exported CSV and JSON files you provide. The tool never posts, closes, labels, or changes anything on a hosting platform, calls no APIs, and makes no network requests. Collecting the exports from a package registry or the GitHub API is left to you.

## Install

```bash
pip install .
# or, for development
pip install -e ".[dev]"
```

Requires Python 3.11+. No runtime dependencies.

## Inputs

| Flag | Format | Meaning |
| --- | --- | --- |
| `--downloads` | CSV with columns `month,downloads` | Downloads per month. |
| `--stars` | JSON list of `{"date": "YYYY-MM-DD", "stars": N}` | Cumulative star counts. Each month uses its last snapshot. |
| `--dependents` | CSV with columns `month,dependents` | Dependent count per month. |

Months are `YYYY-MM`. A CSV month may appear once; a duplicate is an error. At least one input is required.

## Usage

```bash
adoption-metrics-snapshot --downloads downloads.csv --stars stars.json --dependents dependents.csv \
  [--through YYYY-MM] [--format md|json] [--out FILE] [--badge badge.json] [--fail-on-gaps]
```

Run from source without installing:

```bash
PYTHONPATH=src python -m adoption_metrics_snapshot --downloads examples/downloads.csv
```

## Measures

- **Growth %** (downloads): the change from the last month with a download value, as a percent of that value.
- **Stars Δ** and **Dependents Δ**: the change from the last month with a value. A gap does not reset the baseline, so the first value after a gap shows the change across the whole gap.
- **Sparklines**: one glyph per month (`▁` to `█`), scaled to each series' own range. Missing months are a space.
- **Badge**: the latest month's downloads, as `N` or `N.Nk`, in shields.io endpoint format.

## Output

- `--format md` writes the trends, a monthly table, the gaps per series, and the note on how growth is measured.
- `--format json` writes `months` (one object per month, with `null` for gaps) and `gaps` per series.
- `--badge FILE` writes the endpoint JSON alongside either format.

Numbers are not filled in or interpolated.

## Exit Codes

| Code | Meaning |
| --- | --- |
| 0 | Report written. |
| 1 | `--fail-on-gaps` is set and an input is missing a month inside the reported range. |
| 2 | An input is unreadable or invalid, or no input was given. |

## Non-goals

- Fetching download, star, or dependent data from any service.
- Forecasting or interpolating missing months.
- Attributing downloads to versions, platforms, or countries.
- Judging whether a project is healthy.

## Development

```bash
pip install -e ".[dev]"
pytest -q
ruff check src tests
```

See [validation.md](validation.md) for the executed evidence, [issues.md](issues.md) for known defects, and [backlog.md](backlog.md) for planned work.
