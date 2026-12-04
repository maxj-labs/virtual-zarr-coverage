# What a survey run costs

A survey can be made more comprehensive along two axes: **how many collections** it covers and **how many granules** it opens in each. This page puts numbers on both, so a run can be sized before it is started.

Cost is given in the units that actually bind: granules opened, data moved, and hours. Dollar figures are small beside those and are given at the end as rough guides.

The numbers are estimates made on 2026-12-04, from a CMR inventory taken on 2026-11-05. [Where they come from](#where-the-numbers-come-from) lists every input and how far each can be trusted.

## The short version

- **Inside us-west-2, cost is hours, and not many.** Every array-like collection at 5 granules each is about 29,000 granules, roughly 40 hours on one machine at the design estimate of 5 s per granule.
- **Outside AWS, cost is data moved, and it grows fast.** The same run downloads about 8,200 GB and takes about three weeks of continuous transfer at the rate measured from one workstation.
- **A few collections with very large granules dominate the download.** Skipping granules over 1 GB removes about 70% of the volume and 3% of the collections.
- **Adding collections buys coverage quickly at first.** The 1,000 most-used collections are 90% of recorded use; the remaining 5,000 are the other 10%.
- **Adding granules per collection buys little for a change that persists, and a lot for rare odd granules.** Two granules straddle a layout change that splits the record; finding a 1-in-100 odd granule with even odds takes about 70.

## Axis 1: how many collections

CMR lists 9,577 cloud-hosted collections. 6,022 of them are in an array format the survey reads (netCDF, HDF5, HDF4, GeoTIFF, COG) and have at least one granule. Ranked by CMR's recorded use, which is the order `discover --top N` follows:

| Scope | Share of recorded use | Share of granules |
|---|---:|---:|
| Top 100 | 44% | 10% |
| Top 500 | 75% | 36% |
| Top 1,000 | 90% | 48% |
| Top 2,000 | 98% | 62% |
| All 6,022 | 100% | 100% |

Use is concentrated, granules less so: the long tail of rarely used collections holds half the archive's granules.

## Axis 2: how many granules per collection

`sample --n-bins N` takes N granules per collection, evenly spaced through the collection's granules in order of revision date, the oldest and newest included.

What more granules buy depends on what is being looked for.

**A change that persists** (a codec switched on partway through the record and left on) puts the oldest and newest granules on opposite sides, so two granules already show it. More granules narrow down where it happened; they do not make it more likely to be seen.

**An era that comes and goes** is seen only if a granule lands inside it. With N evenly spaced granules, an era covering more than about 1/(N-1) of the record is always hit.

**Rare odd granules** scattered through the record are found by chance. If a fraction *p* of granules are odd, N granules include at least one with probability 1-(1-p)^N:

| Odd granules | N=2 | N=5 | N=10 | N=25 | N=100 |
|---|---:|---:|---:|---:|---:|
| 1 in 7 | 27% | 54% | 79% | 98% | 100% |
| 1 in 20 | 10% | 23% | 40% | 72% | 99% |
| 1 in 100 | 2% | 5% | 10% | 22% | 63% |
| 1 in 1,000 | 0.2% | 0.5% | 1% | 2.5% | 10% |

The first row is a real case: one granule in a seven-granule sample of SWOT L2 LR SSH was one line shorter than the rest, which is what another assessment's grade for that collection turned on.

Two limits apply whatever N is:

- 451 of the 6,022 collections have five granules or fewer, and 1,424 have a hundred or fewer, so a larger N stops adding granules there.
- CMR does not serve granules past position 1,000,000 in a sorted listing. For the 295 collections larger than that, samples are spread across the newest million revisions only.

## The two axes together

### Granules opened

This is the count of attempts, and the count of CMR requests the `sample` phase makes, to within a few per collection.

| Collections | N=2 | N=5 | N=10 | N=25 | N=100 |
|---|---:|---:|---:|---:|---:|
| Top 100 | 200 | 500 | 1,000 | 2,500 | 10,000 |
| Top 500 | 1,000 | 2,500 | 5,000 | 12,486 | 49,851 |
| Top 1,000 | 1,997 | 4,988 | 9,968 | 24,879 | 99,077 |
| Top 2,000 | 3,990 | 9,945 | 19,830 | 49,205 | 193,711 |
| All 6,022 | 11,828 | 28,877 | 56,391 | 134,779 | 493,409 |

### Inside us-west-2 (`--access direct`)

Granules are read in place with range requests, so nothing is downloaded and the cost is time. Hours on one machine, at 5 s per granule:

| Collections | N=2 | N=5 | N=10 | N=25 | N=100 |
|---|---:|---:|---:|---:|---:|
| Top 100 | 0.3 | 0.7 | 1.4 | 3.5 | 14 |
| Top 500 | 1.4 | 3.5 | 7 | 17 | 69 |
| Top 1,000 | 3 | 7 | 14 | 35 | 138 |
| Top 2,000 | 6 | 14 | 28 | 68 | 269 |
| All 6,022 | 16 | 40 | 78 | 187 | 685 |

The 5 s figure is this project's design estimate and has not been measured in region. The attempt loop is sequential; splitting the run by DAAC across machines divides the wall-clock time and not the total.

`--read-check` is not available in this mode: it compares against a local copy of the granule.

### Outside AWS (`--access external`)

Each sampled granule is downloaded whole by `prefetch` and parsed from disk, so the cost is data moved. Gigabytes downloaded, which is also the disk the cache needs:

| Collections | N=2 | N=5 | N=10 | N=25 | N=100 |
|---|---:|---:|---:|---:|---:|
| Top 100 | 95 | 238 | 477 | 1,191 | 4,765 |
| Top 500 | 348 | 869 | 1,738 | 4,324 | 17,244 |
| Top 1,000 | 586 | 1,465 | 2,931 | 7,305 | 29,067 |
| Top 2,000 | 1,425 | 3,555 | 7,096 | 17,654 | 69,925 |
| All 6,022 | 3,639 | 8,198 | 15,291 | 34,952 | 117,944 |

Hours, at the 4.5 MB/s measured from one workstation, download and attempts together:

| Collections | N=2 | N=5 | N=10 | N=25 | N=100 |
|---|---:|---:|---:|---:|---:|
| Top 100 | 6 | 15 | 30 | 74 | 296 |
| Top 500 | 22 | 54 | 108 | 269 | 1,071 |
| Top 1,000 | 37 | 91 | 182 | 454 | 1,808 |
| Top 2,000 | 89 | 221 | 441 | 1,097 | 4,343 |
| All 6,022 | 226 | 510 | 952 | 2,176 | 7,349 |

Almost all of that is download. Parsing a cached granule took about half a second. `--read-check` adds about 60% to each figure, because it reads every variable back.

### Very large granules

The download is dominated by a small number of collections whose granules are tens or hundreds of gigabytes. At N=5 over all collections, the 20 heaviest account for 42% of the volume and the 100 heaviest for 64%.

`prefetch --max-granule-size` skips a collection when a sampled granule exceeds the limit. With a 1 GB limit:

| Collections | N | Download | With a 1 GB limit | Collections kept |
|---|---:|---:|---:|---:|
| Top 100 | 2 | 95 GB | 23 GB | 90 of 100 |
| Top 100 | 5 | 238 GB | 57 GB | 90 of 100 |
| Top 1,000 | 2 | 586 GB | 169 GB | 948 of 1,000 |
| Top 1,000 | 5 | 1,465 GB | 421 GB | 948 of 1,000 |
| All 6,022 | 2 | 3,639 GB | 961 GB | 5,833 of 6,022 |
| All 6,022 | 5 | 8,198 GB | 2,380 GB | 5,833 of 6,022 |

The collections skipped are not a random 3%: they include large, heavily used products, and a report from a capped run should say so.

## Sizing a run

| Aim | Run | Cost |
|---|---|---|
| A first look from a laptop | Top 100, N=2, 1 GB limit, external | 23 GB, about 2 hours |
| Most of what people use, from outside AWS | Top 1,000, N=2, 1 GB limit, external | 169 GB, about half a day |
| Every array collection, enough granules to see persistent changes and common odd ones | All, N=5, direct | about 29,000 granules, about 40 hours in region |
| A deeper look at the most-used | Top 500, N=25, direct | about 12,500 granules, about 17 hours in region |
| Values checked, not only structure | add `--read-check` to an external run | about 60% more time |

In region, breadth is cheap enough that there is little reason to stop short of every collection. The choice that costs is depth: going from 5 to 100 granules per collection multiplies the run by 17 and still finds a 1-in-1,000 odd granule only one time in ten. Depth is better spent on the collections where a first pass found something.

## In dollars

These are rough, from list prices, and are not what anyone was billed.

- **Compute in region.** At about $0.10 an hour for a general-purpose instance, the 40-hour full run is a few dollars. Compute is not the constraint.
- **Data leaving AWS.** A download from outside the region is egress from NASA's account, at a list price of about $0.09 per GB. The full external run at N=5 is about 8,200 GB, in the region of $700; the top 1,000 at N=2 with a 1 GB limit is about $15. This cost falls on NASA, not on whoever runs the survey, which is a reason to prefer a run in region for anything large.
- **Requests.** CMR searches and S3 range requests number in the tens of thousands for a full run and cost effectively nothing, though CMR's rate limits apply.

## Where the numbers come from

| Input | Source | How far to trust it |
|---|---|---|
| Collections, formats, granule counts | CMR collection search, `cloud_hosted=true`, with granule counts, taken 2026-11-05 | Counts are CMR's as of that date; the archive grows daily. |
| Granule size per collection | CMR granule metadata: a sample of granule sizes per collection, or the collection's catalogued average | Known for 4,379 of the 6,022 array collections. The other 1,643 were given the median for their format (25 to 45 MB), so their volumes are guesses. Catalogued sizes are sometimes wrong by a large factor. |
| Use ranking | CMR `community-usage-metrics`, access counts by short name and version | Covers most collections; those without a count rank last. |
| Download rate, 4.5 MB/s | Four granules of 33 to 84 MB fetched from one workstation outside AWS | One connection on one day. Scale the hours by your own rate. |
| Attempt time on a cached granule, 0.5 s | Median over 15 netCDF-4 granules in one run | Small sample; HDF4 granules were faster. |
| Read-check time, 0.13 s per MB | Two granules | Indicative only. |
| Attempt time in region, 5 s | This project's design estimate | Not measured. The first run in region should replace it. |
| Prices | AWS list prices as generally published | Rough, and not NASA's actual rates. |

The grids assume the run is sequential and that every sampled granule is attempted. They leave out retries, timeouts and the collections `discover` skips as non-array formats.
