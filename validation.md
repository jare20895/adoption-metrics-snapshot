# Validation

Run from the project folder on Linux with Python 3.12. Tests and lint ran in a virtualenv with `pip install -e ".[dev]"`. CLI checks ran from a separate fresh virtualenv with a non-editable `pip install .`. The inputs are hand-written sample data, not real project metrics.

## Commands Run

```bash
pytest -q
ruff check src tests
ruff format --check src tests

adoption-metrics-snapshot --downloads examples/downloads.csv --stars examples/stars.json --dependents examples/dependents.csv --badge <scratch>/badge.json
adoption-metrics-snapshot --downloads examples/downloads.csv --stars examples/stars.json --fail-on-gaps    # exit code checked
adoption-metrics-snapshot --downloads examples/downloads.csv --through 2026-03 --format json
adoption-metrics-snapshot --downloads <scratch>/bad.csv                                                    # exit code checked
adoption-metrics-snapshot                                                                                  # exit code checked
PYTHONPATH=src python -I -m adoption_metrics_snapshot --downloads examples/downloads.csv --through 2026-02
adoption-metrics-snapshot --version
```

## Input Used

- `downloads.csv`: January to September 2026, with **April missing**.
- `stars.json`: twelve snapshots. **May has none**, so the May star count is a gap.
- `dependents.csv`: January to September, complete.

## Output Produced

### Tests and lint

- `pytest -q`: `20 passed in 0.02s`
- `ruff check src tests`: `All checks passed!`
- `ruff format --check src tests`: formatted before the final check.

### Report (all three inputs)

```
- Months: 2026-01 to 2026-09 (9)
- Downloads trend: `▁▁▂ ▃▅▄▆█`
- Stars trend: `▁▂▃▃ ▅▅▆█`
- Dependents trend: `▁▂▂▂▃▅▅▆█`

| Month | Downloads | Growth % | Stars | Stars Δ | Dependents | Dependents Δ |
| 2026-01 | 420 | — | 214 | — | 12 | — |
| 2026-02 | 515 | +22.6% | 251 | +37 | 14 | +2 |
| 2026-03 | 610 | +18.4% | 298 | +47 | 14 | +0 |
| 2026-04 | — | — | 352 | +54 | 17 | +3 |
| 2026-05 | 980 | +60.7% | — | — | 21 | +4 |
| 2026-06 | 1,240 | +26.5% | 411 | +59 | 26 | +5 |
| 2026-07 | 1,190 | -4.0% | 430 | +19 | 26 | +0 |
| 2026-08 | 1,530 | +28.6% | 472 | +42 | 31 | +5 |
| 2026-09 | 2,010 | +31.4% | 603 | +131 | 38 | +7 |

- downloads gaps: 2026-04
- stars gaps: 2026-05
- dependents gaps: none
```

Badge JSON: `{"color": "blue", "label": "downloads/month", "message": "2.0k", "schemaVersion": 1}`

### Other runs

| Command | Exit | Result |
| --- | --- | --- |
| full report, `--badge` | 0 | Report and badge written. |
| `--downloads ... --stars ... --fail-on-gaps` | 1 | Gaps in downloads (April) and stars (May). |
| `--through 2026-03 --format json` | 0 | Months `2026-01`, `2026-02`, `2026-03`; no gaps in that range. |
| `--downloads` with header `day,count` | 2 | `expected columns month,downloads` on stderr. |
| no input flags | 2 | `provide at least one input` on stderr. |

## Why This Demonstrates Correct Behavior

- Downloads growth in May is +60.7%, computed from March's 610 because April has no value: 980 / 610 − 1. A naive month-to-month comparison would have dropped the row or called it zero. The report instead says growth is measured from the last known month.
- Stars Δ for June is +59, which is 411 − 352 from April across the May gap. The same rule applies to the gap in the stars series.
- The percent values match by hand: February is 515 / 420 − 1 = +22.6%; July is 1,190 / 1,240 − 1 = −4.0%.
- The badge reports 2010 as `2.0k`, the latest value with a download count.

## Not Verified

- Real registry or GitHub exports (out of scope for this tool; see `issues.md`).
- Rendering of the sparklines in a browser or on GitHub.
