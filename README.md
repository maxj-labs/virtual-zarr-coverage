# virtual-zarr-coverage

Tracks which cloud-hosted NASA CMR collections can be read as one virtual Zarr store today, and what each of the rest would need, so NASA program managers, DAAC operators and VirtualiZarr maintainers can see at a glance where the archive stands and which piece of work would unlock the most data.

## What it answers

A virtual Zarr store presents a collection's existing files as one array, without copying or rewriting them. Whether that works for a given collection depends on how its files were written. This survey opens a sample of granules from each collection and reports what it finds.

- **Which collections can be read as one virtual Zarr store today?** Each collection gets a readiness, from "ready as is" to "blocked on a feature", and the report counts them in collections and in granules.
- **What would unlock the most data?** Every missing capability is listed with the collections that need it and the collections for which it is the only thing missing. That table is a ranked list of what to build next.
- **What exactly is in the way for one collection?** Each collection has a row naming what it requires, such as a codec that changed in 2020 or time units that differ per file, with the granules on each side of the difference.
- **What does a reader library need to fix?** Every reader failure is grouped by format and by what the parser lacks, with a script that reproduces it.

It does not answer how fast or how costly access is, which virtual stores already exist, or whether a product's values are scientifically right.

## What it tells you

Each collection is described by the **features** it requires and gets a **readiness**:

| Readiness | Meaning |
|---|---|
| Ready as is | The sampled granules join with released tools and nothing to decide. |
| Ready with released settings | Released tools do it, given the build choices listed. |
| Needs a review | Nothing is missing from the tools; someone who knows the product has to settle a question about the data. |
| Blocked on a feature | At least one feature it requires is not in released tools. |
| Not assessed | The survey could not look at part of it. |

An example, from a check on a handful of collections (not survey results):

| Collection | Readiness | Features required |
|---|---|---|
| `GPM_3IMERGDF` | Ready as is | nothing |
| `M2TMNXAER` | Ready with released settings | Time units set per granule |
| `SWOT_L2_LR_SSH_EXPERT_D` | Ready with released settings | A per-collection reader setting; granules with no axis to join along (a new dimension) |
| `Daymet_Daily_V4R1_2129` | Blocked on a feature | A codec chain that changes between granules; a chunk length that changes along the join axis |
| `MOD09GA` | Blocked on a feature | HDF4 reader: a layout without the data-block references it expects |

Across collections, the report counts how many need each feature and for how many it is the only thing missing, in collections and in granules.

> **What this measures.** A sample of granules per collection, not every granule: "ready" means no blocker appeared in the sample. By default the survey checks that a virtual reference can be *built* and that granules agree with each other; it reads values back and compares them with the source file only when run with `--read-check`. Counts are weighted by granule count, not by volume or use. A feature marked *prototype* has been done only with unreleased codecs or store features.

## Status

The published results page shows a small pilot run. A survey of every array-like collection has not been published yet.

## How it works

The pipeline runs in five phases:

1. **Discover** collections from CMR.
2. **Sample** granules stratified across each collection's revisions.
3. **Parsability**: can VirtualiZarr produce a `ManifestStore` from a granule URL?
4. **Datasetability** / **Datatreeability**: can the `ManifestStore` be loaded as an `xarray.Dataset` or `xarray.DataTree`?
5. **Cubability**: do the sampled granules agree closely enough to be combined into one coherent virtual store, and if not, how do they differ?

Each failure is bucketed into an empirical taxonomy, and each difference between granules is classed by what it would take to join them anyway. Both are restated as the features a collection requires.

## What a run costs

In AWS us-west-2, a run over every array-like collection at five granules each is roughly a day on one machine and a few dollars. From outside AWS the same run moves about 8 TB and is not advisable beyond a first look. See [What a survey run costs](https://nasa-impact.github.io/virtual-zarr-coverage/design/cost/).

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

To check a new environment first, use the ten collections in `config/smoke_collections.csv`: `uv run vzc discover --short-names config/smoke_collections.csv`.

## Documentation

The full documentation site is at <https://nasa-impact.github.io/virtual-zarr-coverage/>:

- [Latest survey results](https://nasa-impact.github.io/virtual-zarr-coverage/results/): what each collection needs, the features table, per-DAAC and per-collection rollups.
- [Usage and run modes](https://nasa-impact.github.io/virtual-zarr-coverage/): per-phase commands, `--access` modes, `--read-check`, overrides, reproducing a single failure, granule cache.
- [Glossary](https://nasa-impact.github.io/virtual-zarr-coverage/glossary/) and [failure taxonomy](https://nasa-impact.github.io/virtual-zarr-coverage/design/taxonomy/) for terms and bucket meanings.
- [Architecture](https://nasa-impact.github.io/virtual-zarr-coverage/design/architecture/) for the full design walk-through, including [features and readiness](https://nasa-impact.github.io/virtual-zarr-coverage/design/architecture/#features).
- [What a survey run costs](https://nasa-impact.github.io/virtual-zarr-coverage/design/cost/): hours, executor cost and data-provider cost by collections covered and granules opened.
- [Contributing](https://nasa-impact.github.io/virtual-zarr-coverage/contributing/): dev setup, tests, regenerating committed figures, extending the taxonomy.

## License

Distributed under the terms of the [MIT](https://spdx.org/licenses/MIT.html) license.
