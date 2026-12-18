# Cost estimates

These scripts produce the numbers in `docs/cost.md` and the data for the figure on that page. They use only the Python standard library.

```
python scripts/cost/estimates.py   # tables, and docs/assets/cost-data.json
```

Rates and measured speeds are in `_inputs.py`. `docs/javascripts/cost-explorer.js` has its own copy of the rates. Change both together.

## Input

`data/collections.csv` has one row per cloud-hosted CMR collection: format family, granule count, granule size and recorded use. `join_inputs.py` builds it from two files that are not in this repository:

- **CMR inventory**, taken on 2026-11-05: `benchmarks/cost/data/cmr_cloud_inventory.csv` in [NASA-IMPACT/cloud-optimized-data-access](https://github.com/NASA-IMPACT/cloud-optimized-data-access). `size_source` says where each granule size comes from.
- **CMR usage counts**, taken on 2026-12-03: the JSON response of `https://cmr.earthdata.nasa.gov/search/community-usage-metrics`.

To update the input, get new copies of both files and run:

```
python scripts/cost/join_inputs.py cmr_cloud_inventory.csv usage_metrics.json
```

Then run `estimates.py` and update the tables in `docs/cost.md`.
