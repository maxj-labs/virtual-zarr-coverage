# What a survey run costs

A survey can be made more comprehensive along two axes: **how many collections** it covers and **how many granules** it opens in each. This page puts numbers on both, so a run can be sized before it is started.

Every run is costed three ways:

- **hours**, on one machine working through the granules in turn;
- **cost to the executor**, the compute and storage whoever runs the survey pays for;
- **cost to the data provider**, the requests and data transfer billed to the account that holds the archive.

Dollar figures are at market rates: public list prices, listed under [Rates used](#rates-used). They are not what anyone was billed.

The numbers are estimates made on 2026-12-04, from a CMR inventory taken on 2026-11-05. [Where the numbers come from](#where-the-numbers-come-from) lists every input and how far each can be trusted.

## The short version

- **In us-west-2 a full run is cheap for everyone.** Every array-like collection at 5 granules each takes about 30 hours on one machine and costs the executor about $3 and the data provider about $0.40.
- **Outside AWS the same run costs the data provider about $740** in data transfer, takes about three weeks, and costs the executor about $510, most of it storage for the downloaded granules.
- **Running it as Lambda functions cuts 30 hours to about 15 minutes** for about $4 instead of $3. Three collections have granules too large for a function and still need a machine.
- **A few collections with very large granules dominate the download.** Outside AWS, skipping granules over 1 GB removes about 70% of the volume and 3% of the collections.
- **Adding collections buys coverage quickly at first.** The 1,000 most-used collections are 90% of recorded use.
- **Adding granules per collection buys little for a change that persists, and a lot for rare odd granules.**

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

## Granules opened

The count of attempts, and of CMR requests the `sample` phase makes, to within a few per collection.

| Collections | N=2 | N=5 | N=10 | N=25 | N=100 |
|---|---:|---:|---:|---:|---:|
| Top 100 | 200 | 500 | 1,000 | 2,500 | 10,000 |
| Top 500 | 1,000 | 2,500 | 5,000 | 12,486 | 49,851 |
| Top 1,000 | 1,997 | 4,988 | 9,968 | 24,879 | 99,077 |
| Top 2,000 | 3,990 | 9,945 | 19,830 | 49,205 | 193,711 |
| All 6,022 | 11,828 | 28,877 | 56,391 | 134,779 | 493,409 |

## How time is estimated

The time for one granule is taken as the time to transfer it plus the time to parse it:

- **Parsing** uses times measured on cached granules: 0.41 s for netCDF-4 and HDF5, 0.03 s for HDF4.
- **Transfer** is the granule's size divided by a rate: 85 MB/s inside us-west-2, and 4.5 MB/s outside AWS.

This charges every run for moving the whole granule. Outside AWS that is what happens. In region, `--access direct` reads only the parts of a file the parser asks for, so the in-region figures are a ceiling on the data moved; how the many small requests that replaces it compare in time has not been measured.

## In us-west-2

One on-demand machine in the region, reading from the provider's bucket. Data transfer inside a region is free to both sides, so the provider pays only for requests.

**Hours**

| Collections | N=2 | N=5 | N=10 | N=25 | N=100 |
|---|---:|---:|---:|---:|---:|
| Top 100 | 0.3 | 0.8 | 1.7 | 4.1 | 17 |
| Top 500 | 1.2 | 3.1 | 6.1 | 15 | 61 |
| Top 1,000 | 2.1 | 5.3 | 11 | 26 | 104 |
| Top 2,000 | 5.0 | 13 | 25 | 63 | 247 |
| All 6,022 | 13 | 30 | 56 | 127 | 434 |

Transfer is nine-tenths of this: of the 30 hours for every collection at N=5, about 27 are transfer and 3 are parsing.

**Cost to the executor** (machine time)

| Collections | N=2 | N=5 | N=10 | N=25 | N=100 |
|---|---:|---:|---:|---:|---:|
| Top 100 | $0.03 | $0.08 | $0.17 | $0.42 | $1.67 |
| Top 500 | $0.12 | $0.31 | $0.62 | $1.54 | $6.14 |
| Top 1,000 | $0.21 | $0.53 | $1.06 | $2.65 | $11 |
| Top 2,000 | $0.51 | $1.27 | $2.53 | $6.30 | $25 |
| All 6,022 | $1.32 | $2.99 | $5.60 | $13 | $44 |

**Cost to the data provider** (S3 requests, at one request per 8 MB read)

| Collections | N=2 | N=5 | N=10 | N=25 | N=100 |
|---|---:|---:|---:|---:|---:|
| Top 100 | <$0.01 | $0.01 | $0.02 | $0.06 | $0.24 |
| Top 500 | $0.02 | $0.04 | $0.09 | $0.22 | $0.87 |
| Top 1,000 | $0.03 | $0.07 | $0.15 | $0.37 | $1.48 |
| Top 2,000 | $0.07 | $0.18 | $0.36 | $0.89 | $3.54 |
| All 6,022 | $0.18 | $0.42 | $0.78 | $1.78 | $6.01 |

`--read-check` is not available in this mode: it compares against a local copy of the granule.

## One machine or many functions

The hours above are for one machine working through granules in turn. The work divides cleanly by collection, so it can be spread out. Two ways to do that, for the in-region run:

- **Several machines.** Splitting the collections across *k* machines divides the hours by *k* and leaves the cost unchanged.
- **Lambda functions.** One function per collection, or per granule, up to 1,000 running at once.

| Run | One machine | Per collection, in Lambda | Per granule, in Lambda |
|---|---|---|---|
| Top 1,000, N=5 | 5.3 h, $0.53 | 14 min, $0.81 | 5 min, $1.48 |
| Top 500, N=25 | 15 h, $1.54 | 15 min, $1.94 | 5 min, $3.95 |
| All 6,022, N=5 | 30 h, $2.99 | 14 min, $3.82 | 8 min, $7.66 |
| All 6,022, N=25 | 127 h, $13 | 15 min, $13 | 17 min, $35 |
| All 6,022, N=100 | 434 h, $44 | 22 min, $45 | 63 min, $127 |

The Lambda figures are for 2 GB functions with 10 GB of scratch disk and an assumed 5 s start-up each. The data provider's cost is the same in every column: the same bytes are read.

What the table says:

- **Lambda turns days into minutes for about the same money.** One function per collection costs 3% to 55% more than one machine and finishes in 15 to 22 minutes whatever the size of the run, because the time is set by the longest single collection, not by the total.
- **One function per granule is not better.** It pays the start-up cost many more times, which nearly triples the bill, and at large N it is slower too, because the 1,000-at-once limit becomes the bottleneck.
- **Sixteen machines is the middle course:** the full N=5 run in under 2 hours for the same $3, with nothing to repackage.

What it leaves out:

- **Three collections do not fit.** A function runs for at most 15 minutes, which at 85 MB/s is a 76 GB granule; three collections have larger ones. They need a machine, about 6.5 hours at N=5, and the "one machine" column includes them while the Lambda columns do not.
- **27 collections have granules over 10 GB,** the largest scratch disk a function can have. They work only if the function reads ranges in place instead of downloading the file.
- **Collections with many large granules need several functions.** At N=5, 7 collections are split across more than one; at N=100, 205.
- **The survey does not run in Lambda today.** It would need a packaged image, results written to shared storage instead of local disk, credentials in each function, and a step to merge results. That work is not costed here.
- **New AWS accounts start with a lower limit than 1,000 concurrent functions,** and the transfer rate inside a function has not been measured.

## Outside AWS

Each sampled granule is downloaded whole by `prefetch` and parsed from disk. The executor's cost is a comparable machine at the same hourly rate plus block storage for the downloaded granules for the length of the run. The provider's cost is the data leaving their bucket for the internet.

**Gigabytes downloaded**, which is also the disk the cache needs:

| Collections | N=2 | N=5 | N=10 | N=25 | N=100 |
|---|---:|---:|---:|---:|---:|
| Top 100 | 95 | 238 | 477 | 1,191 | 4,765 |
| Top 500 | 348 | 869 | 1,738 | 4,324 | 17,244 |
| Top 1,000 | 586 | 1,465 | 2,931 | 7,305 | 29,067 |
| Top 2,000 | 1,425 | 3,555 | 7,096 | 17,654 | 69,925 |
| All 6,022 | 3,639 | 8,198 | 15,291 | 34,952 | 117,944 |

**Hours**

| Collections | N=2 | N=5 | N=10 | N=25 | N=100 |
|---|---:|---:|---:|---:|---:|
| Top 100 | 5.9 | 15 | 30 | 74 | 295 |
| Top 500 | 22 | 54 | 108 | 268 | 1,069 |
| Top 1,000 | 36 | 91 | 182 | 453 | 1,804 |
| Top 2,000 | 88 | 220 | 440 | 1,095 | 4,335 |
| All 6,022 | 226 | 509 | 949 | 2,171 | 7,329 |

`--read-check` adds about 60% to each figure, because it reads every variable back.

**Cost to the executor** (machine time plus storage)

| Collections | N=2 | N=5 | N=10 | N=25 | N=100 |
|---|---:|---:|---:|---:|---:|
| Top 100 | $0.66 | $1.87 | $4.52 | $17 | $184 |
| Top 500 | $2.99 | $11 | $31 | $154 | $2,128 |
| Top 1,000 | $6.00 | $24 | $77 | $409 | $5,928 |
| Top 2,000 | $23 | $108 | $386 | $2,228 | $33,658 |
| All 6,022 | $113 | $509 | $1,687 | $8,533 | $95,464 |

Storage is most of this and grows with the square of the run: more gigabytes, held for more hours. Of the $509 for every collection at N=5, $457 is storage. Clearing each collection's granules once it has been attempted, which `prefetch` does not do today, would remove nearly all of it.

**Cost to the data provider** (data transfer out to the internet)

| Collections | N=2 | N=5 | N=10 | N=25 | N=100 |
|---|---:|---:|---:|---:|---:|
| Top 100 | $8.58 | $21 | $43 | $107 | $429 |
| Top 500 | $31 | $78 | $156 | $389 | $1,516 |
| Top 1,000 | $53 | $132 | $264 | $657 | $2,521 |
| Top 2,000 | $128 | $320 | $639 | $1,551 | $5,695 |
| All 6,022 | $328 | $738 | $1,350 | $3,021 | $9,056 |

These apply the published price tiers to the run's own volume, starting at $0.09 per GB. A provider already moving more than 150 TB a month pays $0.05 for each further gigabyte, which would make the full N=5 run about $410.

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

| Aim | Run | Hours | Executor | Data provider |
|---|---|---:|---:|---:|
| A first look from a laptop | Top 100, N=2, 1 GB limit, outside AWS | 1.4 | $0.15 | $2 |
| Most of what people use, from outside AWS | Top 1,000, N=2, 1 GB limit, outside AWS | 11 | $1.26 | $15 |
| Every array collection, from outside AWS | All, N=5, outside AWS | 509 | $509 | $738 |
| Every array collection | All, N=5, in region | 30 | $2.99 | $0.42 |
| The same, in a quarter of an hour | All, N=5, in region, Lambda per collection | 0.25 | $3.82 | $0.42 |
| A deeper look at the most-used | Top 500, N=25, in region | 15 | $1.54 | $0.22 |
| Every array collection, in depth | All, N=25, in region | 127 | $13 | $1.78 |

In region, breadth is cheap enough that there is little reason to stop short of every collection, and the choice between one machine and Lambda is about waiting, not money. Outside AWS, the same full run costs the data provider about 1,750 times as much and the executor about 170 times as much, so anything beyond a first look belongs in region.

The choice that costs everywhere is depth: going from 5 to 100 granules per collection multiplies the run by about 15 and still finds a 1-in-1,000 odd granule only one time in ten. Depth is better spent on the collections where a first pass found something.

## Rates used

Public list prices as found in December 2026. The machine rate is from third-party listings for us-west-2. The storage rate is from AWS's own pages; the request, transfer and Lambda rates are from third-party guides, and those sources quote them for US East, not Oregon. US regions usually share these prices, but check the us-west-2 pricing pages before relying on a figure.

| Item | Rate |
|---|---|
| Machine, general purpose, 2 vCPU and 8 GB (`m7i.large`, on demand, us-west-2) | $0.1008 per hour |
| Block storage (`gp3`) | $0.08 per GB-month |
| Lambda compute, x86 | $0.0000166667 per GB-second |
| Lambda requests | $0.20 per million |
| Lambda scratch disk above 512 MB | $0.0000000309 per GB-second |
| S3 GET requests | $0.0004 per thousand |
| Data transfer, S3 to compute in the same region | free |
| Data transfer out to the internet | $0.09 per GB for the first 10 TB a month, then $0.085, $0.07, and $0.05 above 150 TB |

Spot machines are listed at a little under 40% of the on-demand rate, and Arm Lambda functions at about 20% less than x86. Neither is used here.

## Where the numbers come from

| Input | Source | How far to trust it |
|---|---|---|
| Collections, formats, granule counts | CMR collection search, `cloud_hosted=true`, with granule counts, taken 2026-11-05 | Counts are CMR's as of that date; the archive grows daily. |
| Granule size per collection | CMR granule metadata: a sample of granule sizes per collection, or the collection's catalogued average | Known for 4,379 of the 6,022 array collections. The other 1,643 were given the median for their format (25 to 45 MB), so their volumes are guesses. Catalogued sizes are sometimes wrong by a large factor. |
| Use ranking | CMR `community-usage-metrics`, access counts by short name and version | Covers most collections; those without a count rank last. |
| Parse time, 0.41 s (netCDF-4, HDF5) and 0.03 s (HDF4) | Median over 15 and 14 cached granules in one run on one workstation | Small samples. GeoTIFF was not measured and is given the netCDF-4 figure. |
| Transfer rate outside AWS, 4.5 MB/s | Four granules of 33 to 84 MB fetched from one workstation | One connection on one day. Scale the hours by your own rate. |
| Transfer rate in region, 85 MB/s | AWS's design guidance for one S3 request stream | **Not measured.** The first run in region should replace it; the in-region hours and Lambda figures scale with it. |
| Read-check time, 0.13 s per MB | Two granules | Indicative only. |
| Lambda start-up, 5 s; memory, 2 GB | Assumed | Not measured. Start-up decides how much more per-granule functions cost than per-collection ones. |
| Lambda limits: 15 minutes, 10 GB scratch disk, 1,000 at once | AWS's published quotas | The concurrency limit is adjustable and lower for new accounts. |
| Prices | See [Rates used](#rates-used) | List prices from third-party listings, not a provider's actual rates. |

The grids assume every sampled granule is attempted once. They leave out retries, timeouts, CMR's own costs, and the collections `discover` skips as non-array formats.
