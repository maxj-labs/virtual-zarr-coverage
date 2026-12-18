# virtual-zarr-coverage

This project surveys cloud-hosted NASA CMR collections. It finds which collections VirtualiZarr can open as a single virtual Zarr store, and what prevents this for the other collections. The intended readers are NASA program staff, DAAC operators, and VirtualiZarr maintainers.

A virtual Zarr store gives access to the existing files of a collection as one array. The files are not copied or changed.

For each collection, the survey takes a sample of granules. It tries to parse each granule, open it in xarray, and combine the granules. The report lists each problem that the survey finds. Examples are a parser failure, a codec or chunk shape that changes between granules, and time units that are different in each file. The report records each problem as a feature that the collection requires. It also records whether released software supports that feature.

The table below is an example of the output. It is from a test on a small number of collections. It is not a survey result.

| Collection | Readiness | Features required |
|---|---|---|
| `GPM_3IMERGDF` | Ready as is | None |
| `M2TMNXAER` | Ready with released settings | Time units that are set in each granule |
| `SWOT_L2_LR_SSH_EXPERT_D` | Ready with released settings | A reader setting for this collection. A new dimension to join the granules along. |
| `Daymet_Daily_V4R1_2129` | Blocked on a feature | A codec chain that changes between granules. A chunk length that changes along the join axis. |
| `MOD09GA` | Blocked on a feature | An HDF4 file layout that the HDF4 parser cannot read |

For each feature, the report also gives the number of collections and granules that require it. It gives the number of collections for which it is the only missing feature.

!!! note "What this measures"

    The survey examines a sample of granules from each collection. "Ready" means that the survey found no problem in the sample. By default, the survey checks that VirtualiZarr can build a virtual reference and that the granules are consistent with each other. It does not read data values. With `--read-check`, the survey reads each variable through the virtual reference and compares it with the source file. A feature with the status *prototype* works only with codecs or store features that are not released.

The published results are from a pilot run on a small number of collections. Results for all array-like collections are not published.

## Where to find things

- [Survey results](results/index.md): the readiness and required features of each collection, with totals for each DAAC and format.
- [Coverage over time](results/history.md): how the results change between VirtualiZarr releases.
- [Glossary](glossary.md): definitions of the terms on this site, such as *granule*, *DAAC*, `ManifestStore`, and *cubability*.
- [Failure taxonomy](design/taxonomy.md): the definition of each failure category.
- [Survey design](design/architecture.md): how the survey works.
- [Cost of a run](design/cost.md): hours and cost for different numbers of collections and granules.
- [Contributing](contributing.md): development setup, tests, and how to publish results.

The remaining sections of this page tell you how to run the survey.

## How it works

The pipeline has five phases:

1. **Discover**: get the collections from CMR and write them to `output/state.json`.
2. **Sample**: select granules from each collection, spread across its revisions.
3. **Parsability**: test whether VirtualiZarr can produce a `ManifestStore` from a granule URL.
4. **Datasetability** and **Datatreeability**: test whether the `ManifestStore` can be loaded as an `xarray.Dataset` or an `xarray.DataTree`. The two tests are independent. Some files with groups fail the `Dataset` test with `CONFLICTING_DIM_SIZES` and pass the `DataTree` test.
5. **Cubability**: test whether the sampled granules are consistent enough to combine into one virtual store. If they are not, record how they differ. This phase runs only for collections in which all sampled granules pass the `Dataset` test.

Each failure is assigned to a category in the [failure taxonomy](design/taxonomy.md).

## Quick start

Install the dependencies:

```bash
uv sync
```

Earthdata Login credentials are required in `~/.netrc`. If you do not have an account, create one at [Earthdata Login](https://urs.earthdata.nasa.gov/). The two access modes use the same `.netrc` entry.

Start with a small number of collections. Examine the errors before you start a large run.

```bash
uv run vzc discover --top 20
uv run vzc sample --n-bins 2
uv run vzc prefetch         # only for --access external
uv run vzc attempt --access external
uv run vzc render
```

On AWS compute in us-west-2, omit `prefetch` and use `--access direct`.

To test a new environment, use the ten collections in `config/smoke_collections.csv`:

```bash
uv run vzc discover --short-names config/smoke_collections.csv
```

You can run each command again safely:

- `discover` and `sample` give the same result when you run them again.
- `attempt` continues where it stopped. It does not repeat a granule that is already in the results.
- `render` only reads the results. You can run it again after a change to the taxonomy, and it downloads nothing.

In us-west-2, a run on all array-like collections with five granules per collection takes approximately 26 hours on one machine. Outside AWS, the same run downloads approximately 8 TB. Outside AWS, use the survey only for small runs. See [the cost of a run](design/cost.md).

## Run options

### Which collections: `--top`, `--top-per-provider`, `--short-names`

With no option, `discover` gets all cloud-hosted EOSDIS collections. There are thousands. Use this only for a full survey. For a smaller run, use one of these options:

- `--top N`: the N most-used collections in all EOSDIS providers. CMR's `usage_score` sets the order.
- `--top-per-provider N`: the N most-used collections from each provider. Use this to include the smaller DAACs.
- `--short-names PATH`: only the collections that are listed in a CSV file. Use this to compare the survey with a different assessment of the same collections.

You can use only one of these options in a run. You cannot use them together with `--limit`.

#### A list of collections: `--short-names`

The CSV file must have a header row with a `short_name` column. A `version` column is optional. An empty `version` cell means all versions. The survey ignores all other columns, so you can use an existing inventory file without changes.

For example, [EarthDataVirtualizabilityScore](https://github.com/alex-s-gardner/EarthDataVirtualizabilityScore) grades a list of collections. Its `results/inventory.csv` file starts with `sensor,short_name,version,level,...`. To survey the same collections:

```bash
git clone https://github.com/alex-s-gardner/EarthDataVirtualizabilityScore ../EarthDataVirtualizabilityScore

# show which rows match a collection, and write nothing
uv run vzc discover --short-names ../EarthDataVirtualizabilityScore/results/inventory.csv --dry-run

# write the collections to output/state.json
uv run vzc discover --short-names ../EarthDataVirtualizabilityScore/results/inventory.csv
```

After this, `sample`, `prefetch`, and `attempt` operate as usual.

`discover` sends one CMR query for each different `(short_name, version)` row. It searches the same cloud-hosted EOSDIS collections as the other options. A row can match no collection, or more than one collection. This does not stop the run. The summary gives the number of these rows and their names:

```text
discover (dry-run): 4 collections (4 array-like, 0 skipped as non-array format)
short-names: 4 rows (2 resolved, 1 ambiguous, 1 unmatched)
  unmatched: ATL99 v001
  ambiguous: MUR-JPL-L4-GLOB matched 2 collections, all kept (C1-POCLOUD v4.1, C2-POCLOUD v4.2)
```

A row with no version frequently matches more than one version of a short name. The survey keeps all of them. Each version is a separate CMR collection, and the survey tests each one separately. To select one version, add it to the `version` column.

#### Comparison with EarthDataVirtualizabilityScore: `compare`

First run `sample` and `attempt` on the listed collections. Then `compare` examines the run against the `results/virtualizability.csv` file of EarthDataVirtualizabilityScore, one criterion at a time:

```bash
uv run vzc compare --scores ../EarthDataVirtualizabilityScore/results/virtualizability.csv --out output/comparison.md
```

`compare` reads `output/state.json` and `output/results/`, as `render` does. It gives one label to each collection:

| Label | Meaning |
|---|---|
| `AGREE` | The survey measured each criterion that the scores have a value for, and each result is the same. |
| `DISAGREE` | The two sides measured the same criterion and got different results for one criterion or more. The notes identify each one. |
| `BLIND_SPOT` | No result is different, but the scores have a value that the survey does not have. The survey does not measure some criteria: grid, time dimension, metadata locality, and chunk size. For some collections the survey cannot do a check: it found no dimension to join along, it has fewer than two granules, or the cubability result is `EXCLUDED_BY_POLICY`. |
| `NOT_COMPARABLE` | The collection is not in the survey run, or the two sides have no criterion in common. |

`compare` uses these criteria:

- Parsing.
- Opening as an `xarray.Dataset`.
- Chunk shape.
- Concatenation: partial chunks in the interior, and extents that are different on the other axes.
- Data type.
- Codec chain.
- Variable set.
- CF attributes.
- The need for a new dimension to join the granules along. `compare` uses this criterion only when the scores table has a `time_dim` column.

Collections below level 3 keep the cubability result `EXCLUDED_BY_POLICY`. `compare` still uses the results from their granules. The survey reports some differences that the scores have no column for. An example is the stored fill value. These differences are in the notes. They do not change the label.

The two sides take their samples of granules independently. They can also use different versions of VirtualiZarr. Thus a `DISAGREE` row does not show which side is correct. Possible causes are a bug on one side, a difference in versions, or a difference between granules that only one sample contains. Examine each `DISAGREE` row.

### Granules per collection: `--n-bins`

`--n-bins N` takes N granules from each collection. The default is 5. The survey puts the granules of a collection in the order of CMR's `revision_date` and takes them at equal intervals.

Use 2 for fast tests. Use a larger number to find results that change between runs and granules that are different from the others in a collection. The report shows these as `partial_pass`. [The cost of a run](design/cost.md) gives the cost of each choice.

### Access mode: `--access direct` or `--access external`

NASA's EOSDIS S3 buckets are in `us-west-2`. They permit direct S3 reads only from that region.

- `--access direct` is the default. It uses temporary S3 credentials from Earthdata Login. The compute must be in `us-west-2`. This mode is faster and does not use the HTTPS gateway. It does not use the cache. Outside the region, the usual failure is `403 Forbidden`, which is the taxonomy category `FORBIDDEN`.
- `--access external` uses HTTPS URLs with an Earthdata Login token. It operates from any location. `prefetch` downloads the granules to a local cache, and `attempt` reads only from the cache. If a granule is not in the cache, `attempt` records a failure immediately.

`sample` records the `s3_url` and the `https_url` of each granule. Thus you can change `--access` between runs and you do not have to sample again.

### Cloud OPeNDAP and DMR++ sidecar files

Some collections are available through cloud OPeNDAP. `discover` records this as `collections.has_cloud_opendap`. The value is true when the collection is associated with the cloud Hyrax UMM-S record.

For each sampled granule of these collections, `sample` writes `granules.dmrpp_granule_url`. The value is the `https_url` with `.dmrpp` added. `DMRPPParser` reads this URL. You can use it when the HDF5 parser fails.

### Show the selected collections: `--list`

Examine the selection before you use it for a series of runs. `--list` adds a table of collections to the totals:

| Value | Output |
|---|---|
| `none` (default) | Totals only. |
| `skipped` | The number of skipped collections for each declared format and reason, and a table of the skipped collections. |
| `array` | The array-like collections only. These are the collections that `sample` uses. |
| `all` | The array-like and the skipped collections, with a `skip_reason` column. The column is empty for array-like collections. |

With `--top` and `--top-per-provider`, the table is in order of popularity and has `rank` and `usage_score` columns. With the other options, these columns are empty. The `opendap` column shows `Y` for collections that are available through cloud OPeNDAP. For these collections you can use DMR++ sidecar files and `DMRPPParser`.

```bash
# show the 50 most-used array-like collections
uv run vzc discover --top 50 --list array --dry-run

# show which collections were removed, and the reason
uv run vzc discover --top 50 --list skipped --dry-run

# show all collections, with the reason for each skipped one
uv run vzc discover --top 50 --list all --dry-run
```

Each row has an Earthdata Search URL: `https://search.earthdata.nasa.gov/search?q=<concept_id>`. Most terminals let you open it with a click. To get the UMM-JSON record of a collection, use `investigate <concept_id> --mode native`. The script that it writes prints the search URL and the CMR concept URL.

You can use `--list` with or without `--dry-run`. Without `--dry-run`, `discover` also writes `output/state.json`.

### Dry run: `--dry-run`

To see the collections that `discover` would get, without writing `output/state.json`:

```bash
uv run vzc discover --top 20 --dry-run
```

### The granule cache: `prefetch`

With `--access external`, `attempt` reads granules from a local cache at `~/.cache/virtual-zarr-coverage/`. It does not download them. Use `prefetch` to fill the cache first:

```bash
uv run vzc prefetch --cache-max-size 50GB
```

`prefetch` goes through the collections in order of `popularity_rank`. It downloads the `https_url` of each sampled granule. To change the cache location, set the `VZC_CACHE_DIR` environment variable.

`prefetch` checks the size limit after each collection, not after each granule. Thus the collection that goes above the limit is downloaded completely before `prefetch` stops. See [Inspecting the local cache](contributing.md#inspecting-the-local-cache) for the layout of the cache.

### Check the data values: `--read-check`

Parsing and opening a granule do not read a chunk. Thus a reference that points to the wrong bytes passes the two tests. With `--access external` the granule is on disk, and `attempt` can check the references against it:

```bash
uv run vzc prefetch
uv run vzc attempt --access external --read-check
```

For each granule that parses, `attempt` reads each variable through the virtual store. It compares the values, before decoding, with the same variable in the cached file. It does not check text variables or very large variables. The report gets a "Read validation" section. This check is available only for HDF5 and netCDF-4 files.

## Investigate a failure

After a run, the usual next step is to examine one failure. `investigate` writes a Python script for a concept ID. The script needs no other files.

```bash
# a script that repeats the VirtualiZarr steps of the survey for a collection
uv run vzc investigate C1996881146-POCLOUD > vz_C1996881146.py

# a script that examines the file with its native library
uv run vzc investigate C1214470488-ASF --mode native > native_C1214470488.py

# write the script to a file
uv run vzc investigate G1245678901-ASF --mode native --out probes/G1245678901.py
```

There are two modes:

- `--mode virtual` is the default. The script repeats the parser, `Dataset`, and `DataTree` calls of the survey.
- `--mode native` prints the UMM-JSON record and the `direct` and `external` data links. If it can identify the format, it also prints the structure of the file with the applicable library (h5py, netCDF4, astropy, zarr, or tifffile). Use this mode for a collection that `discover` skipped, because such a collection has no recorded failure to repeat.

`investigate` reads `output/state.json` if the file exists. If the concept ID is not in the file, it makes one or two CMR calls. Thus it operates in a new checkout and in one with survey results.

Run the script with `uv run python vz_C1996881146.py`. You can also use the script as a start for your own virtualization work. Change the keyword arguments as necessary.

## Settings for one collection

Many collections fail with the default settings and parse correctly with different keyword arguments. Examples:

- `group="science"`, for an HDF5 file that has its science variables in a sub-group.
- `drop_variables=`, to omit one variable with a compound data type.
- `skip_dataset = true`, for a collection whose dimensions cannot be put in one `Dataset`.

Record these settings in `config/collection_overrides.toml`. Each subsequent `attempt` uses them:

```toml
[C1996881146-POCLOUD]
parser = { group = "science", drop_variables = ["status_flag"] }
dataset = { loadable_variables = [] }
notes = "Top-level group has no array vars; descend to /science."

[C2208418228-POCLOUD]
skip_dataset = true
notes = "to_virtual_dataset raises ConflictingDimSizes; datatree path works."
```

The `notes` field is mandatory for each entry that has settings. Thus the file is also a reviewable record of what was learned about each collection.

When `attempt` starts, it checks the file. It stops if an entry is incorrect. It checks these things:

- The format of each concept ID.
- The permitted keys.
- The keyword argument names, against the signature of each parser.
- Settings that conflict, such as `skip_dataset = true` together with `dataset = {...}`.

The full procedure is:

1. Run `attempt` with the default settings. It records a failure.
2. Run `investigate` to find the cause.
3. Edit `collection_overrides.toml`.
4. Run `attempt` again.

The next `render` marks the collection with `override_applied = true`. See [Per-collection overrides](design/architecture.md#per-collection-overrides) for the full schema and the validation rules.

## Results over time

One run of the pipeline shows the results for one date. *Snapshots* show how the results change between VirtualiZarr releases. They also let you test a branch that is not released against the same sample.

A snapshot is one run of `attempt` and `render` on a fixed sample, with dependencies that are pinned to a date. The fixed sample is `config/locked_sample.json`. This committed file lists the collection and granule pairs. Each snapshot writes a `*.summary.json` digest to `docs/results/history/`. `render --history` makes the [Coverage over time](results/history.md) page from all the digests.

There are two types of snapshot:

- A **release** snapshot is pinned to one date with `[tool.uv] exclude-newer`.
- A **preview** snapshot is pinned to a date and has one or more git overrides in `[tool.uv.sources]`. Use it to test a branch that is not released.

After the fixed sample is set up, the usual procedure is:

```bash
# release: set the exclude-newer date in pyproject.toml, lock, and run
uv lock
uv run vzc run

# preview: add a git override to [tool.uv.sources], lock, and run with a label
uv lock
uv run vzc run --label variable-chunking

# make the history page after you commit the new digests
uv run vzc render --history
```

See [Publishing a snapshot](contributing.md#publishing-a-snapshot) for the full procedure. It includes how to make the fixed sample.

## Query the results

The survey writes two outputs:

- `output/state.json` contains the collections, the sampled granules, and the run metadata.
- `output/results/` contains Parquet files, partitioned by DAAC. They have one row for each granule and phase. `attempt` only adds rows to them.

You can make the report again from these two outputs.

To answer a question such as "which DAACs have the most `UNSUPPORTED_CODEC` failures?", read the Parquet files with pyarrow:

```bash
uv run python -c "
from collections import Counter
import pyarrow.parquet as pq
from pathlib import Path

counts: Counter = Counter()
for shard in Path('output/results').rglob('*.parquet'):
    t = pq.read_table(shard, columns=['daac', 'parse_success', 'parse_error_type'])
    for daac, ok, et in zip(*(t[c].to_pylist() for c in t.column_names)):
        if not ok and et:
            counts[(daac, et)] += 1
for (daac, et), n in counts.most_common(20):
    print(f'{n:5d}  {daac}  {et}')
"
```

To use SQL, install `duckdb` separately and give it the path pattern of the Parquet files. The survey does not include `duckdb`.

For the full design, see [Survey design](design/architecture.md).
