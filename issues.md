# Issues

- [ ] Growth across a gap is a change over several months, but it is shown in a single month's row. Read the gap note before comparing rows.
- [ ] Star snapshots on the same day are resolved by input order: the snapshot that appears last in the JSON wins. Export one snapshot per day to avoid depending on order.
- [ ] Sparklines are scaled per series, so two sparklines cannot be compared visually.
- [ ] Downloads are whatever the user exports; counts from different registries or mirrors are not reconciled.
- [ ] Badge messages use one decimal place for thousands and do not round millions.
