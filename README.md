# virtual-zarr-coverage

Surveys cloud-hosted NASA CMR collections to see which can be opened as a single virtual Zarr store with VirtualiZarr today, and what the rest are missing. It's meant for NASA program staff and DAAC operators who want to know where a collection stands, and for VirtualiZarr maintainers who want to know which gaps block the most data.

For each collection the survey samples a few granules, then tries to parse them, open them in xarray, and combine them. The report lists whatever got in the way: a parser failure, a codec or chunk shape that changes partway through the record, time units that differ per file, and so on. Each of these is tracked as a feature the collection needs, along with whether released tools already handle it.

Example output, from a small test rather than a full survey:

| Collection | Readiness | Features required |
|---|---|---|
| `GPM_3IMERGDF` | Ready as is | nothing |
| `M2TMNXAER` | Ready with released settings | time units set per granule |
| `SWOT_L2_LR_SSH_EXPERT_D` | Ready with released settings | a per-collection reader setting; a new dimension to join along |
| `Daymet_Daily_V4R1_2129` | Blocked on a feature | codec chain changes between granules; chunk length changes along the join axis |
| `MOD09GA` | Blocked on a feature | HDF4 parser can't read this layout |

The report also totals how many collections (and granules) need each feature, and for how many it's the only thing missing.

> **What this measures.** The survey looks at a sample of granules per collection, so "ready" means nothing went wrong in the sample. By default it checks that a virtual reference can be *built* and that granules are consistent with each other — it only reads values back and compares them to the source file when run with `--read-check`. Features marked *prototype* have only been done with unreleased codecs or store features.

The published results are still from a small pilot. A run over every array-like collection hasn't been published yet.

## How it works

The pipeline runs in five phases:

1. **Discover** collections from CMR.
2. **Sample** granules stratified across each collection's revisions.
3. **Parsability**: can VirtualiZarr produce a `ManifestStore` from a granule URL?
4. **Datasetability** / **Datatreeability**: can the `ManifestStore` be loaded as an `xarray.Dataset` or `xarray.DataTree`?
5. **Cubability**: are the sampled granules consistent enough to combine into one virtual store, and if not, how do they differ?

Each failure is bucketed into an empirical taxonomy so the long tail can be triaged.

## Quick start

```bash
uv sync
uv run vzc discover --top 20
uv run vzc sample --n-bins 2
uv run vzc prefetch
uv run vzc attempt --access external
uv run vzc render
```

Requires Earthdata Login credentials in `~/.netrc`. Drop `prefetch` and use `--access direct` instead when running on AWS us-west-2 compute.

A full run is cheap in us-west-2 (about a day on one machine) and impractical from outside AWS (roughly 8 TB of downloads). See [what a survey run costs](https://nasa-impact.github.io/virtual-zarr-coverage/design/cost/).

To check a new environment, start with the ten collections in `config/smoke_collections.csv`:

```bash
uv run vzc discover --short-names config/smoke_collections.csv
```

## Documentation

The full documentation site is at <https://nasa-impact.github.io/virtual-zarr-coverage/>:

- [Latest survey results](https://nasa-impact.github.io/virtual-zarr-coverage/results/): readiness and features per collection, per-DAAC and per-format rollups.
- [Usage and run modes](https://nasa-impact.github.io/virtual-zarr-coverage/): per-phase commands, `--access` modes, `--read-check`, overrides, reproducing a single failure, granule cache.
- [Glossary](https://nasa-impact.github.io/virtual-zarr-coverage/glossary/) and [failure taxonomy](https://nasa-impact.github.io/virtual-zarr-coverage/design/taxonomy/) for terms and bucket meanings.
- [Architecture](https://nasa-impact.github.io/virtual-zarr-coverage/design/architecture/) for the full design walk-through.
- [Cost of a run](https://nasa-impact.github.io/virtual-zarr-coverage/design/cost/): hours and dollars by number of collections and granules.
- [Contributing](https://nasa-impact.github.io/virtual-zarr-coverage/contributing/): dev setup, tests, regenerating committed figures, extending the taxonomy.

## License

Distributed under the terms of the [MIT](https://spdx.org/licenses/MIT.html) license.
