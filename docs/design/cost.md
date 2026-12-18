# What a survey run costs

A survey run has two size settings: the number of collections and the number of granules opened in each collection. This page gives the time and cost for each combination.

Each run has three costs:

- **Hours** on one machine that opens the granules one at a time.
- **Cost to the executor**: compute and storage for the person who runs the survey.
- **Cost to the data provider**: charges to the account that holds the archive. These are requests, data transfer out, and extra storage when a read moves an object to a more expensive storage tier.

Dollar figures use public list prices (see [Rates used](#rates-used)), not actual bills. The estimates were made on 2026-12-04 from a CMR inventory taken on 2026-11-05. [Where the numbers come from](#where-the-numbers-come-from) lists each input and its limits.

## The short version

- **In us-west-2, a full run is cheap for the executor but not for the data provider.** All array collections at 5 granules each take about 26 hours on one machine. The executor pays about $2.65. The data provider pays up to about $300, almost all for storage: a read moves an object in S3 Intelligent-Tiering to the Frequent Access tier, the most expensive one, for 30 days.
- **Outside AWS, the same run costs the data provider about $740 more** for data transfer. It takes about three weeks and costs the executor about $510, mostly for storage of the downloaded granules.
- **Lambda functions cut 26 hours to about 15 minutes** for about $3.50 instead of $2.65. Three collections have granules that are too large for a function and still need a machine.
- **A few collections with very large granules make up most of the download.** Outside AWS, a 1 GB granule size limit removes about 70% of the volume and 3% of the collections.
- **The first collections add the most coverage.** The 1,000 most-used collections have 90% of recorded use.
- **More granules per collection help to find rare odd granules.** They do not help to find a change that persists.

## Estimate a run

Set the number of collections and the number of granules per collection. Each chart shows the cost against the number of collections included. Click a chart to set the number of collections.

<div id="cost-explorer" markdown="0"><noscript>This figure needs JavaScript. The tables below give the same estimates.</noscript></div>

The line and the point are the estimates in the tables on this page. The band and the bar show the range between these limits:

| | Low | High |
|---|---|---|
| Granule size, for the 1,643 collections with no size in CMR | First quartile for the format | Third quartile for the format |
| Time per granule in region | 0.5 s (fastest measured read through the store) | 20 s (slowest measured) |
| Transfer rate outside AWS | 13 MB/s (fastest measured) | 4.5 MB/s (as in the tables) |
| Storage tier of the objects read | All in Frequent Access (no charge) | All in Archive Instant Access (as in the tables) |
| Data transfer price outside AWS | $0.05 per GB | Published price tiers from $0.09 per GB (as in the tables) |

The range is not a statistical confidence interval. Both axes are logarithmic.

## Axis 1: how many collections

CMR lists 9,577 cloud-hosted collections. Of these, 6,022 have an array format that the survey reads (netCDF, HDF5, HDF4, GeoTIFF, COG) and at least one granule. The table ranks them by CMR's recorded use. `discover --top N` uses the same order.

| Scope | Share of recorded use | Share of granules |
|---|---:|---:|
| Top 100 | 44% | 10% |
| Top 500 | 75% | 36% |
| Top 1,000 | 90% | 48% |
| Top 2,000 | 98% | 62% |
| All 6,022 | 100% | 100% |

Use is concentrated in a few collections. Granules are not: the rarely used collections hold half of the granules.

## Axis 2: how many granules per collection

`sample --n-bins N` takes N granules per collection at equal intervals by revision date, including the oldest and the newest.

The value of more granules depends on the type of difference:

- **A change that persists**, such as a codec turned on partway through the record. The oldest and newest granules differ, so N=2 finds it. More granules only show where it occurred.
- **A period that starts and ends.** N granules always find a period longer than about 1/(N-1) of the record.
- **Rare odd granules.** If a fraction *p* of granules are odd, the probability that N granules include at least one is 1-(1-p)^N:

| Odd granules | N=2 | N=5 | N=10 | N=25 | N=100 |
|---|---:|---:|---:|---:|---:|
| 1 in 7 | 27% | 54% | 79% | 98% | 100% |
| 1 in 20 | 10% | 23% | 40% | 72% | 99% |
| 1 in 100 | 2% | 5% | 10% | 22% | 63% |
| 1 in 1,000 | 0.2% | 0.5% | 1% | 2.5% | 10% |

The first row is a real case: in a seven-granule sample of SWOT L2 LR SSH, one granule was one line shorter than the others.

Two limits apply for all N:

- 451 of the 6,022 collections have 5 granules or fewer, and 1,424 have 100 or fewer.
- CMR does not serve granules after position 1,000,000 in a sorted list. For the 295 larger collections, the sample covers only the newest million revisions.

## Granules opened

The number of attempts for each run. The `sample` phase makes about the same number of CMR requests.

??? note "Table: granules opened"

    | Collections | N=2 | N=5 | N=10 | N=25 | N=100 |
    |---|---:|---:|---:|---:|---:|
    | Top 100 | 200 | 500 | 1,000 | 2,500 | 10,000 |
    | Top 500 | 1,000 | 2,500 | 5,000 | 12,486 | 49,851 |
    | Top 1,000 | 1,997 | 4,988 | 9,968 | 24,879 | 99,077 |
    | Top 2,000 | 3,990 | 9,945 | 19,830 | 49,205 | 193,711 |
    | All 6,022 | 11,828 | 28,877 | 56,391 | 134,779 | 493,409 |

## How time is estimated

The time for one granule is the transfer time plus the parse time:

- **Parse time**, measured on cached granules: 0.41 s for netCDF-4 and HDF5, 0.03 s for HDF4.
- **Transfer time**: granule size divided by 97 MB/s in us-west-2 (measured from a JupyterHub there) or 4.5 MB/s outside AWS.

Outside AWS, the full granule is transferred, so the model applies directly. In region, `--access direct` reads only the byte ranges that the parser requests. That transfers less data but is not always faster:

| Granule | Parse through the store | Model |
|---|---:|---:|
| IMERG, 28 MB | about 0.5 s | about 0.7 s |
| MERRA-2, 505 MB | about 20 s | about 6 s |

At 0.5 s per granule, the full N=5 run takes 4 hours. At 20 s, it takes 160 hours. Two collections are not enough to choose, so the tables use the model, which is between the two.

A first run in region agrees with the model. With `--access direct`, 20 granules from ten collections took 4.0 s per granule. That gives 32 hours for the full N=5 run of about 29,000 granules. The tables give 26.

The in-region rate was the same for one stream and for parallel 8 MB ranges. The limit is thus the machine's network, not S3.

## In us-west-2

One on-demand machine in the region reads from the provider's bucket. Data transfer in a region is free. The provider pays for requests and, if the archive is in S3 Intelligent-Tiering, for the storage tier that each read object moves to.

??? note "Table: hours"

    | Collections | N=2 | N=5 | N=10 | N=25 | N=100 |
    |---|---:|---:|---:|---:|---:|
    | Top 100 | 0.3 | 0.7 | 1.5 | 3.7 | 15 |
    | Top 500 | 1.1 | 2.7 | 5.4 | 14 | 54 |
    | Top 1,000 | 1.9 | 4.7 | 9.3 | 23 | 93 |
    | Top 2,000 | 4.5 | 11 | 22 | 55 | 219 |
    | All 6,022 | 12 | 26 | 49 | 113 | 386 |

For all collections at N=5, about 23 of the 26 hours are transfer and 3 are parsing.

??? note "Table: cost to the executor (machine time)"

    | Collections | N=2 | N=5 | N=10 | N=25 | N=100 |
    |---|---:|---:|---:|---:|---:|
    | Top 100 | $0.03 | $0.07 | $0.15 | $0.37 | $1.48 |
    | Top 500 | $0.11 | $0.27 | $0.55 | $1.36 | $5.44 |
    | Top 1,000 | $0.19 | $0.47 | $0.94 | $2.35 | $9.35 |
    | Top 2,000 | $0.45 | $1.12 | $2.24 | $5.58 | $22 |
    | All 6,022 | $1.17 | $2.65 | $4.97 | $11 | $39 |

??? note "Table: cost to the data provider (S3 requests, at one request per 8 MB read)"

    | Collections | N=2 | N=5 | N=10 | N=25 | N=100 |
    |---|---:|---:|---:|---:|---:|
    | Top 100 | <$0.01 | $0.01 | $0.02 | $0.06 | $0.24 |
    | Top 500 | $0.02 | $0.04 | $0.09 | $0.22 | $0.87 |
    | Top 1,000 | $0.03 | $0.07 | $0.15 | $0.37 | $1.48 |
    | Top 2,000 | $0.07 | $0.18 | $0.36 | $0.89 | $3.54 |
    | All 6,022 | $0.18 | $0.42 | $0.78 | $1.78 | $6.01 |

??? note "Table: cost to the data provider (storage tier, if every granule read was in the Archive Instant Access tier)"

    | Collections | N=2 | N=5 | N=10 | N=25 | N=100 |
    |---|---:|---:|---:|---:|---:|
    | Top 100 | $3.43 | $8.58 | $17 | $43 | $172 |
    | Top 500 | $13 | $31 | $63 | $156 | $621 |
    | Top 1,000 | $21 | $53 | $105 | $263 | $1,046 |
    | Top 2,000 | $51 | $128 | $255 | $636 | $2,517 |
    | All 6,022 | $131 | $295 | $550 | $1,258 | $4,246 |

This is the larger provider cost, and it is an upper limit. See [Storage tiers](#storage-tiers).

`--read-check` is not available in this mode, because it needs a local copy of the granule.

## Storage tiers

Most of NASA's cloud archive is in S3 Intelligent-Tiering. S3 moves each object between three tiers based on the time since the last read:

| Tier | When an object is in it | Storage price per GB-month |
|---|---|---:|
| Frequent Access | read in the last 30 days | $0.023 |
| Infrequent Access | not read for 30 days | $0.0125 |
| Archive Instant Access | not read for 90 days | $0.004 |

A read is free at the time. But it moves the object to Frequent Access for 30 days, then to Infrequent Access for 60 days. The provider pays the difference in storage price:

- about $0.036 per gigabyte read from Archive Instant Access;
- about $0.011 per gigabyte read from Infrequent Access;
- nothing for an object already in Frequent Access.

Effects on the survey:

- **The charge applies to the full object.** This page assumes that a read of 1 MB from a 1 GB granule moves the full gigabyte, so `--access direct` costs the provider the same as a full download. This is an inference: AWS lists the operations that count as access and does not exclude range reads.
- **The storage-tier table is an upper limit.** It assumes that every granule is in Archive Instant Access. At the Infrequent Access rate, each figure is about 30% of the value shown.
- **A reader cannot see the tier of an object.** A HEAD request reports only the storage class (Intelligent-Tiering) and the two opt-in archive tiers. Only the bucket owner can see the tier, in an S3 Inventory report or in storage metrics. A HEAD request does not count as access.
- **The same cost applies outside AWS.** A download is a read. This cost is added to the data-transfer cost below.

To decrease this cost:

- **Use a fixed sample.** A second read of the same granules in 30 days costs the provider almost nothing. A new sample costs the full amount.
- **Set a granule size limit.** With a 1 GB limit, the full N=5 run costs at most about $86 instead of $295.
- **Add collections before granules.** Five times the granules per collection costs five times as much.
- **Ask the provider.** With an inventory report, the sample can use objects that are already in Frequent Access.

### Archive tiers

Intelligent-Tiering also has two opt-in archive tiers. An object in an archive tier cannot be read until it is restored, which takes hours. In direct mode, the survey makes a HEAD request before each read. It records an archived object as not assessed and does not read it. The first runs in region found no such objects.

## One machine or many functions

The work can be divided by collection. There are two methods for the in-region run:

- **Several machines.** With *k* machines, the hours are divided by *k* and the cost is the same.
- **Lambda functions.** One function per collection, or one per granule, with a maximum of 1,000 at the same time.

| Run | One machine | Per collection, in Lambda | Per granule, in Lambda |
|---|---|---|---|
| Top 1,000, N=5 | 4.7 h, $0.47 | 15 min, $0.73 | 4 min, $1.41 |
| Top 500, N=25 | 14 h, $1.36 | 15 min, $1.73 | 4 min, $3.74 |
| All 6,022, N=5 | 26 h, $2.65 | 15 min, $3.51 | 7 min, $7.36 |
| All 6,022, N=25 | 113 h, $11 | 15 min, $12 | 17 min, $34 |
| All 6,022, N=100 | 386 h, $39 | 20 min, $40 | 61 min, $122 |

The Lambda figures assume 2 GB functions with 10 GB of scratch disk and a 5 s start-up time. The data provider's cost is the same in every column.

Results:

- **One function per collection costs 4% to 55% more than one machine and takes 15 to 20 minutes for all run sizes.** The longest collection sets the time.
- **One function per granule is worse.** It pays the start-up cost many more times, so it costs about three times as much. At large N it is also slower, because of the limit of 1,000 concurrent functions.
- **Sixteen machines do the full N=5 run in less than 2 hours** for the same $2.65, with no changes to the survey.

Limits:

- **Three collections are too large.** A function runs for 15 minutes at most, which at 97 MB/s is an 87 GB granule. These collections need a machine for about 6 hours at N=5. The "One machine" column includes them. The Lambda columns do not.
- **27 collections have granules larger than 10 GB,** the maximum scratch disk. For these, the function must read ranges and not download the file.
- **Large collections need more than one function:** 5 collections at N=5, and 174 at N=100.
- **The survey does not run in Lambda today.** It needs a packaged image, shared storage for results, credentials in each function, and a step to merge results. That work is not costed here.
- **Not measured:** the transfer rate in a function. New AWS accounts also have a concurrency limit lower than 1,000.

## Outside AWS

`prefetch` downloads each sampled granule in full, and the survey parses it from disk. The executor pays for a machine at the same hourly rate, plus block storage for the downloaded granules during the run. The provider pays for data transfer to the internet, plus the same [storage tier](#storage-tiers) cost as in region.

??? note "Table: gigabytes downloaded (also the disk space that the cache needs)"

    | Collections | N=2 | N=5 | N=10 | N=25 | N=100 |
    |---|---:|---:|---:|---:|---:|
    | Top 100 | 95 | 238 | 477 | 1,191 | 4,765 |
    | Top 500 | 348 | 869 | 1,738 | 4,324 | 17,244 |
    | Top 1,000 | 586 | 1,465 | 2,931 | 7,305 | 29,067 |
    | Top 2,000 | 1,425 | 3,555 | 7,096 | 17,654 | 69,925 |
    | All 6,022 | 3,639 | 8,198 | 15,291 | 34,952 | 117,944 |

??? note "Table: hours"

    | Collections | N=2 | N=5 | N=10 | N=25 | N=100 |
    |---|---:|---:|---:|---:|---:|
    | Top 100 | 5.9 | 15 | 30 | 74 | 295 |
    | Top 500 | 22 | 54 | 108 | 268 | 1,069 |
    | Top 1,000 | 36 | 91 | 182 | 453 | 1,804 |
    | Top 2,000 | 88 | 220 | 440 | 1,095 | 4,335 |
    | All 6,022 | 226 | 509 | 949 | 2,171 | 7,329 |

`--read-check` adds about 60% to each figure, because it reads every variable.

??? note "Table: cost to the executor (machine time plus storage)"

    | Collections | N=2 | N=5 | N=10 | N=25 | N=100 |
    |---|---:|---:|---:|---:|---:|
    | Top 100 | $0.66 | $1.87 | $4.52 | $17 | $184 |
    | Top 500 | $2.99 | $11 | $31 | $154 | $2,128 |
    | Top 1,000 | $6.00 | $24 | $77 | $409 | $5,928 |
    | Top 2,000 | $23 | $108 | $386 | $2,228 | $33,658 |
    | All 6,022 | $113 | $509 | $1,687 | $8,533 | $95,464 |

Most of this is storage: $457 of the $509 for all collections at N=5. It increases with the square of the run size, because more gigabytes are kept for more hours. `prefetch` does not delete a collection's granules after the attempt. If it did, almost all of the storage cost would be removed.

??? note "Table: cost to the data provider (data transfer out to the internet)"

    | Collections | N=2 | N=5 | N=10 | N=25 | N=100 |
    |---|---:|---:|---:|---:|---:|
    | Top 100 | $8.58 | $21 | $43 | $107 | $429 |
    | Top 500 | $31 | $78 | $156 | $389 | $1,516 |
    | Top 1,000 | $53 | $132 | $264 | $657 | $2,521 |
    | Top 2,000 | $128 | $320 | $639 | $1,551 | $5,695 |
    | All 6,022 | $328 | $738 | $1,350 | $3,021 | $9,056 |

These figures apply the published price tiers to the volume of the run alone, starting at $0.09 per GB. A provider that already transfers more than 150 TB a month pays $0.05 per additional gigabyte, which makes the full N=5 run about $410.

### Very large granules

A few collections with granules of tens or hundreds of gigabytes make up most of the download. For all collections at N=5, the 20 largest make up 42% of the volume and the 100 largest make up 64%.

`prefetch --max-granule-size` skips a collection if a sampled granule is larger than the limit. With a 1 GB limit:

| Collections | N | Download | With a 1 GB limit | Collections kept |
|---|---:|---:|---:|---:|
| Top 100 | 2 | 95 GB | 23 GB | 90 of 100 |
| Top 100 | 5 | 238 GB | 57 GB | 90 of 100 |
| Top 1,000 | 2 | 586 GB | 169 GB | 948 of 1,000 |
| Top 1,000 | 5 | 1,465 GB | 421 GB | 948 of 1,000 |
| All 6,022 | 2 | 3,639 GB | 961 GB | 5,833 of 6,022 |
| All 6,022 | 5 | 8,198 GB | 2,380 GB | 5,833 of 6,022 |

The skipped collections are not a random 3%. They include large, heavily used products, and a report from such a run must say so.

## Sizing a run

| Aim | Run | Hours | Executor | Data provider |
|---|---|---:|---:|---:|
| A first look from a laptop | Top 100, N=2, 1 GB limit, outside AWS | 1.4 | $0.15 | $2 + up to $1 |
| Most of what people use, from outside AWS | Top 1,000, N=2, 1 GB limit, outside AWS | 11 | $1.26 | $15 + up to $6 |
| Every array collection, from outside AWS | All, N=5, outside AWS | 509 | $509 | $738 + up to $295 |
| Every array collection | All, N=5, in region | 26 | $2.65 | up to $295 |
| The same, in a quarter of an hour | All, N=5, in region, Lambda per collection | 0.25 | $3.51 | up to $295 |
| A deeper look at the most-used | Top 500, N=25, in region | 14 | $1.36 | up to $156 |
| Every array collection, in depth | All, N=25, in region | 113 | $11 | up to $1,258 |

The provider figures are the storage-tier upper limit, plus data transfer for runs outside AWS. Request charges are less than a dollar in all rows.

- **In region, use the provider's cost to set the size of a run.** The executor's cost is small. The choice between one machine and Lambda changes the time, not the cost.
- **Run anything larger than a first look in region.** Outside AWS, the same full run costs the provider about 3.5 times as much and the executor about 190 times as much.
- **Do not add granules to every collection.** An increase from 5 to 100 granules per collection multiplies the run and the provider's cost by about 15, and still finds a 1-in-1,000 odd granule only one time in ten. Add granules only to collections where a first pass found a difference.
- **Repeat a run on the same granules,** not on a new sample.

## Rates used

Public list prices from December 2026. The storage rate is from AWS's pages. The machine rate is from third-party listings for us-west-2. The request, transfer and Lambda rates are from third-party guides that quote US East prices. US regions usually have the same prices, but check the us-west-2 pricing pages before you rely on a figure.

| Item | Rate |
|---|---|
| Machine, general purpose, 2 vCPU and 8 GB (`m7i.large`, on demand, us-west-2) | $0.1008 per hour |
| Block storage (`gp3`) | $0.08 per GB-month |
| Lambda compute, x86 | $0.0000166667 per GB-second |
| Lambda requests | $0.20 per million |
| Lambda scratch disk above 512 MB | $0.0000000309 per GB-second |
| S3 GET requests | $0.0004 per thousand |
| S3 Intelligent-Tiering storage | $0.023 (Frequent Access), $0.0125 (Infrequent Access), $0.004 (Archive Instant Access) per GB-month |
| Data transfer, S3 to compute in the same region | free |
| Data transfer out to the internet | $0.09 per GB for the first 10 TB a month, then $0.085, $0.07, and $0.05 above 150 TB |

Spot machines cost a little less than 40% of the on-demand rate. Arm Lambda functions cost about 20% less than x86. These rates are not used here.

## Where the numbers come from

| Input | Source | Limits |
|---|---|---|
| Collections, formats, granule counts | CMR collection search with `cloud_hosted=true`, 2026-11-05 | Correct on that date. The archive grows daily. |
| Granule size per collection | CMR granule metadata: sampled granule sizes, or the collection's catalogued average | Known for 4,379 of 6,022 collections. The other 1,643 use the format median (25 to 45 MB). Catalogued sizes can be wrong by a large factor. |
| Use ranking | CMR `community-usage-metrics`: access counts by short name and version | Collections with no count rank last. |
| Parse time: 0.41 s (netCDF-4, HDF5), 0.03 s (HDF4) | Median of 15 and 14 cached granules, one workstation | Small samples. GeoTIFF was not measured and uses the netCDF-4 value. |
| Transfer rate outside AWS: 4.5 MB/s | Four granules of 33 to 84 MB, one workstation | One connection, one day. A second test gave 8 to 13 MB/s, so the hours could be half of those shown. Scale by your own rate. |
| Transfer rate in region: 97 MB/s | Four granules (two of 505 MB, two of 28 MB) from a JupyterHub in us-west-2, 2026-12-04 | One provider, one machine. Not measured in Lambda. |
| Parse time through the store in region: 0.5 s and about 20 s | The same four granules | Not used in the tables. See [How time is estimated](#how-time-is-estimated). |
| Full-run rate in region: 4.0 s per granule | One `attempt --access direct` run: 20 granules, ten collections, same JupyterHub | A check, not an input. The collections were chosen to cover each access path and are not a typical mix. |
| Read-check time: 0.13 s per MB | Two granules | Approximate. |
| Lambda start-up 5 s, memory 2 GB | Assumed | Not measured. |
| Lambda limits: 15 minutes, 10 GB scratch disk, 1,000 concurrent | AWS published quotas | The concurrency limit is lower for new accounts and can be raised. |
| Storage tier of the granules read | Assumed: all in Archive Instant Access | **Not known.** Only the bucket owner can see it. The figures are an upper limit. |
| A range read moves the full object to Frequent Access | Inferred from AWS's list of operations that count as access | Not confirmed by AWS documentation or by test. If it is wrong, direct mode costs the provider much less. |
| Prices | [Rates used](#rates-used) | List prices, not a provider's actual rates. |

The scripts that make these tables, and their input, are in [`scripts/cost/`](https://github.com/NASA-IMPACT/virtual-zarr-coverage/tree/main/scripts/cost).

The tables assume one attempt per sampled granule. They do not include retries, timeouts, CMR's costs, or the collections that `discover` skips as non-array formats.
