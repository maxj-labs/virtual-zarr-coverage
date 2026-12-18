"""Shared inputs for the cost estimates: the collections and the rates."""

import csv
import statistics
from pathlib import Path

DATA = Path(__file__).resolve().parent / "data" / "collections.csv"

# Formats the survey reads.
FAMILIES = ["netCDF", "HDF5", "HDF4", "GeoTIFF", "COG"]

# Measured. See "Where the numbers come from" in docs/design/cost.md.
PARSE_S = {"netCDF": 0.41, "HDF5": 0.41, "HDF4": 0.03, "GeoTIFF": 0.41, "COG": 0.41}
IN_MBPS = 97.0  # inside us-west-2
OUT_MBPS = 4.5  # outside AWS

# List prices. See "Rates used" in docs/design/cost.md.
VM_PER_H = 0.1008  # m7i.large on demand, us-west-2
DISK_PER_GB_MONTH = 0.08  # gp3 block storage
GET_PER_1000 = 0.0004  # S3 GET
PART_MB = 8  # size of one ranged GET
TIER_PER_GB = 0.036  # extra storage per GB read from Archive Instant Access
EGRESS_TIERS = [(10_000, 0.09), (40_000, 0.085), (100_000, 0.07), (float("inf"), 0.05)]


def load() -> tuple[list[dict], dict[str, list[float]]]:
    """Return the array collections, most used first, and size quartiles by format.

    Each collection gets ``e``, the granule size in GB used for estimates: the
    CMR size, or the median for the format where CMR has none.
    """
    rows = []
    with open(DATA, newline="") as f:
        for r in csv.DictReader(f):
            rows.append(
                dict(
                    fam=r["format_family"],
                    g=int(r["granules"]),
                    gb=float(r["gb_per_granule"] or 0),
                    use=int(r["access_count"]),
                )
            )
    arr = [r for r in rows if r["fam"] in FAMILIES and r["g"] > 0]
    quartiles = {}
    for fam in FAMILIES:
        known = [r["gb"] for r in arr if r["fam"] == fam and r["gb"] > 0]
        q1, _, q3 = statistics.quantiles(known, n=4)
        quartiles[fam] = [q1, statistics.median(known), q3]
    for r in arr:
        r["e"] = r["gb"] if r["gb"] > 0 else quartiles[r["fam"]][1]
    arr.sort(key=lambda r: -r["use"])  # stable: ties keep inventory order
    return arr, quartiles


def egress(gb: float) -> float:
    """Data transfer out to the internet, at the published price tiers."""
    cost = 0.0
    for size, rate in EGRESS_TIERS:
        take = min(gb, size)
        cost += take * rate
        gb -= take
        if gb <= 0:
            break
    return cost
