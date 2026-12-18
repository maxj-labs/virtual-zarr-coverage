# Cost of running

A survey run costs the person who runs it (the executor) and the account that holds the data (the data provider). Both costs depend on the number of collections and the number of granules opened in each collection.

<div id="cost-explorer" markdown="0"><noscript>This figure needs JavaScript. The tables below give the same estimates.</noscript></div>

The line and the point are the modeled cost. The band and the bar show the range between the [limits](#range) below. Both axes are logarithmic. Click a chart to set the number of collections.

Dollar figures use public list prices from December 2026 and a CMR inventory from 2026-11-05. They are not actual bills.

## Modeled costs

The model is for a run on one on-demand machine in us-west-2 that reads from the provider's bucket.

### Cost per terabyte

Almost all of the modeled cost is in proportion to one quantity: the terabytes of granules opened. To estimate a run, find its size and multiply by these rates.

| Cost per terabyte opened | Paid by | In us-west-2 | Outside AWS |
|---|---|---:|---:|
| Machine time | Executor | $0.30 | $6 |
| Disk for the downloads | Executor | none | $56 for all collections at `N=5`. It increases with the size of the run. |
| S3 requests | Data provider | $0.05 | less than $0.01 |
| Storage tier | Data provider | up to $36 | up to $36 |
| Data transfer | Data provider | free | $90 |

In us-west-2, the data provider pays about 100 times as much as the executor. The storage tier is almost all of that cost, and a read of part of a granule costs the same as a read of the full granule. See [Storage tier](#storage-tier).

Terabytes opened:

| Collections | N=2 | N=5 | N=10 | N=25 | N=100 |
|---|---:|---:|---:|---:|---:|
| Top 100 | 0.10 | 0.24 | 0.48 | 1.19 | 4.77 |
| Top 500 | 0.35 | 0.87 | 1.74 | 4.32 | 17 |
| Top 1,000 | 0.59 | 1.47 | 2.93 | 7.30 | 29 |
| Top 2,000 | 1.43 | 3.56 | 7.10 | 18 | 70 |
| All 6,022 | 3.64 | 8.20 | 15 | 35 | 118 |

Example: all 6,022 collections at `N=5` open 8.2 TB. In us-west-2, the executor pays about 8.2 × $0.30 = $2.50, and the data provider pays up to 8.2 × $36 = $295. The model gives $2.65 and $296. The difference is the time to parse each granule, which does not depend on its size, and the S3 requests.

The rest of this section gives the full model.

### Variables

| Variable | Meaning | Source |
|---|---|---|
| `K` | Number of collections, most used first | `discover --top K`. The order is CMR's recorded use. |
| `N` | Granules sampled per collection | `sample --n-bins N` |
| `G` | Granules in the collection | CMR, 2026-11-05 |
| `S` | Granule size in the collection, in GB | CMR. Known for 4,379 of the 6,022 array collections. The others use the median for their format (21 to 45 MB). |
| `n` | Granules opened in the collection: `min(N, G)` | |

### Equations

Each sum is over the `K` collections.

```
seconds  = sum( n × (1000 × S / RATE + PARSE) )
run      = seconds / 3600 × MACHINE

requests = sum( n × ceil(1000 × S / PART) ) × GET
storage  = sum( n × S ) × TIER
provide  = requests + storage
```

`run` is the cost to the executor. `provide` is the cost to the data provider. Data transfer in a region is free for both.

### Constants

| Constant | Value | Source |
|---|---|---|
| `RATE` | 97 MB/s | Measured: four granules read from a JupyterHub in us-west-2 on 2026-12-04. One provider, one machine. |
| `PARSE` | 0.41 s per granule (netCDF-4, HDF5), 0.03 s (HDF4) | Measured: median of 15 and 14 cached granules on one workstation. GeoTIFF and COG were not measured and use 0.41 s. |
| `MACHINE` | $0.1008 per hour | List price, `m7i.large` on demand, us-west-2 |
| `PART` | 8 MB | Assumed size of one S3 request |
| `GET` | $0.0004 per 1,000 requests | List price, S3 GET. The source quotes US East. |
| `TIER` | $0.036 per GB read | Calculated from list prices. See [Storage tier](#storage-tier). |

### Storage tier

`TIER` is the largest modeled cost. Most of NASA's cloud archive is in S3 Intelligent-Tiering, which moves each object between three tiers based on the time since the last read:

| Tier | When an object is in it | Storage price per GB-month |
|---|---|---:|
| Frequent Access | read in the last 30 days | $0.023 |
| Infrequent Access | not read for 30 days | $0.0125 |
| Archive Instant Access | not read for 90 days | $0.004 |

A read is free at the time. But it moves the object to Frequent Access for 30 days, then to Infrequent Access for 60 days. The provider pays the difference in storage price:

```
TIER = (0.023 - 0.004) × 1 month + (0.0125 - 0.004) × 2 months = $0.036 per GB
```

The model makes two assumptions:

- **Every object read is in Archive Instant Access.** A reader cannot see the tier of an object. Only the bucket owner can. An object in Infrequent Access costs about $0.011 per GB, and an object in Frequent Access costs nothing.
- **A read of part of an object moves the full object.** AWS lists the operations that count as access and does not exclude range reads. This is not confirmed by test.

To decrease this cost, use a fixed sample: a second read of the same granules in 30 days costs the provider almost nothing. A granule size limit of 1 GB decreases it by about 70% and removes 3% of the collections.

### Range

The band in the figure is the range between these limits:

| Input | Low | High |
|---|---|---|
| `S`, for the 1,643 collections with no size in CMR | First quartile for the format | Third quartile for the format |
| Seconds per granule | 0.5 s (fastest measured read through the store) | 20 s (slowest measured) |
| `TIER` | $0 (all objects in Frequent Access) | $0.036 (all objects in Archive Instant Access) |

The range is not a statistical confidence interval.

### Tables

??? note "Cost to the executor"

    | Collections | N=2 | N=5 | N=10 | N=25 | N=100 |
    |---|---:|---:|---:|---:|---:|
    | Top 100 | $0.03 | $0.07 | $0.15 | $0.37 | $1.48 |
    | Top 500 | $0.11 | $0.27 | $0.55 | $1.36 | $5.44 |
    | Top 1,000 | $0.19 | $0.47 | $0.94 | $2.35 | $9.35 |
    | Top 2,000 | $0.45 | $1.12 | $2.24 | $5.58 | $22 |
    | All 6,022 | $1.17 | $2.65 | $4.97 | $11 | $39 |

??? note "Cost to the data provider: requests"

    | Collections | N=2 | N=5 | N=10 | N=25 | N=100 |
    |---|---:|---:|---:|---:|---:|
    | Top 100 | <$0.01 | $0.01 | $0.02 | $0.06 | $0.24 |
    | Top 500 | $0.02 | $0.04 | $0.09 | $0.22 | $0.87 |
    | Top 1,000 | $0.03 | $0.07 | $0.15 | $0.37 | $1.48 |
    | Top 2,000 | $0.07 | $0.18 | $0.36 | $0.89 | $3.54 |
    | All 6,022 | $0.18 | $0.42 | $0.78 | $1.78 | $6.01 |

??? note "Cost to the data provider: storage tier"

    | Collections | N=2 | N=5 | N=10 | N=25 | N=100 |
    |---|---:|---:|---:|---:|---:|
    | Top 100 | $3.43 | $8.58 | $17 | $43 | $172 |
    | Top 500 | $13 | $31 | $63 | $156 | $621 |
    | Top 1,000 | $21 | $53 | $105 | $263 | $1,046 |
    | Top 2,000 | $51 | $128 | $255 | $636 | $2,517 |
    | All 6,022 | $131 | $295 | $550 | $1,258 | $4,246 |

The scripts that make these tables and the data for the figure are in [`scripts/cost/`](https://github.com/NASA-IMPACT/virtual-zarr-coverage/tree/main/scripts/cost).

## Unknown costs

The model does not include these costs. No estimate is available for most of them.

| Cost | Paid by | What is known |
|---|---|---|
| S3 credentials | Data provider | A direct read needs temporary S3 credentials from the collection's `s3credentials` endpoint, which the provider operates. The survey requests new credentials when the old ones expire, about one time each hour for each endpoint. The cost of a request to the provider is not known. |
| CMR requests | NASA (CMR) | `sample` makes about one CMR request for each granule opened: about 29,000 for all collections at `N=5`. The cost of a request is not known. |
| S3 requests not in the model | Data provider | The survey makes one HEAD request for each granule, about $0.01 for all collections at `N=5`. A direct read makes many small requests, not one for each 8 MB. The number was not measured. |
| Request logs and metrics | Data provider | If the provider logs each S3 request, each request has an added cost. Provider configurations are not known. |
| Retries and timeouts | Both | The model assumes one attempt for each granule. |
| The actual machine | Executor | A managed JupyterHub costs more than the list price of one machine. The difference is not known. |

## Do not run large surveys outside us-west-2

Outside AWS, the survey downloads each sampled granule in full. This adds two costs:

```
transfer = EGRESS(sum( n × S ))                  added to the provider's cost
disk     = sum( n × S ) × DISK × hours / 730     added to the executor's cost
```

`hours` is `seconds / 3600`, and a month has 730 hours.

| Constant | Value | Source |
|---|---|---|
| `EGRESS` | $0.09 per GB for the first 10 TB in a month, then $0.085, $0.07, and $0.05 above 150 TB | List price, data transfer out to the internet. The source quotes US East. |
| `DISK` | $0.08 per GB-month | List price, `gp3` block storage |
| `RATE` | 4.5 MB/s | Measured: four granules from one workstation. A second test gave 8 to 13 MB/s. |

For all 6,022 collections at `N=5`:

| | In us-west-2 | Outside AWS |
|---|---:|---:|
| Cost to the executor | $2.65 | $509 |
| Cost to the data provider | up to $296 | up to $1,033 |

The executor's cost outside AWS increases with the square of the run size, because more gigabytes are kept on disk for more hours.

In the figure, the low limits outside AWS are a `RATE` of 13 MB/s and an `EGRESS` of $0.05 per GB.

Outside AWS, use the survey only for a small test. For example, the 100 most-used collections at `N=2` with `prefetch --max-granule-size 1GB` cost the executor $0.15 and the provider up to about $3.

??? note "Cost to the executor outside AWS"

    | Collections | N=2 | N=5 | N=10 | N=25 | N=100 |
    |---|---:|---:|---:|---:|---:|
    | Top 100 | $0.66 | $1.87 | $4.52 | $17 | $184 |
    | Top 500 | $2.99 | $11 | $31 | $154 | $2,128 |
    | Top 1,000 | $6.00 | $24 | $77 | $409 | $5,928 |
    | Top 2,000 | $23 | $108 | $386 | $2,228 | $33,658 |
    | All 6,022 | $113 | $509 | $1,687 | $8,533 | $95,464 |

??? note "Cost to the data provider outside AWS: data transfer (add the storage tier cost)"

    | Collections | N=2 | N=5 | N=10 | N=25 | N=100 |
    |---|---:|---:|---:|---:|---:|
    | Top 100 | $8.58 | $21 | $43 | $107 | $429 |
    | Top 500 | $31 | $78 | $156 | $389 | $1,516 |
    | Top 1,000 | $53 | $132 | $264 | $657 | $2,521 |
    | Top 2,000 | $128 | $320 | $639 | $1,551 | $5,695 |
    | All 6,022 | $328 | $738 | $1,350 | $3,021 | $9,056 |
