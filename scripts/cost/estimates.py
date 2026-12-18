"""Print the tables in docs/cost.md and write the data for its figure.

    python scripts/cost/estimates.py

Reads scripts/cost/data/collections.csv. Writes
docs/assets/cost-data.json, which docs/javascripts/cost-explorer.js
reads. The rates in that script must match _inputs.py.
"""

import json
import math
from pathlib import Path

from _inputs import (
    DISK_PER_GB_MONTH,
    FAMILIES,
    GET_PER_1000,
    IN_MBPS,
    OUT_MBPS,
    PARSE_S,
    PART_MB,
    TIER_PER_GB,
    VM_PER_H,
    egress,
    load,
)

FIGURE_DATA = Path(__file__).resolve().parents[2] / "docs/assets/cost-data.json"
INVENTORY_DATE = "2026-11-05"
NS = [2, 5, 10, 25, 100]
MAX_N = max(NS)


def cell(arr, n, mbps):
    granules = sum(min(n, r["g"]) for r in arr)
    gb = sum(min(n, r["g"]) * r["e"] for r in arr)
    parse_h = sum(min(n, r["g"]) * PARSE_S[r["fam"]] for r in arr) / 3600
    transfer_h = gb * 1000 / mbps / 3600
    gets = sum(min(n, r["g"]) * math.ceil(r["e"] * 1000 / PART_MB) for r in arr)
    return granules, gb, parse_h, transfer_h, gets


def in_region(arr, n):
    granules, gb, parse_h, transfer_h, gets = cell(arr, n, IN_MBPS)
    hours = parse_h + transfer_h
    return dict(
        granules=granules,
        gb=gb,
        hours=hours,
        parse_h=parse_h,
        transfer_h=transfer_h,
        executor=hours * VM_PER_H,
        requests=gets / 1000 * GET_PER_1000,
        tier=gb * TIER_PER_GB,
    )


def outside(arr, n):
    granules, gb, parse_h, transfer_h, _ = cell(arr, n, OUT_MBPS)
    hours = parse_h + transfer_h
    disk = gb * DISK_PER_GB_MONTH * (hours / 730)
    return dict(
        granules=granules,
        gb=gb,
        hours=hours,
        parse_h=parse_h,
        transfer_h=transfer_h,
        disk=disk,
        executor=hours * VM_PER_H + disk,
        transfer=egress(gb) + granules / 1000 * GET_PER_1000,
        tier=gb * TIER_PER_GB,
    )


def terabytes(gb):
    tb = gb / 1000
    return f"{tb:.2f}" if tb < 10 else f"{tb:,.0f}"


def dollars(x):
    if x < 10:
        return "<$0.01" if 0 < x < 0.01 else f"${x:,.2f}"
    return f"${x:,.0f}"


def table(title, arr, scopes, fn, key, fmt):
    print(f"\n{title}")
    print("| Collections | " + " | ".join(f"N={n}" for n in NS) + " |")
    print("|---|" + "---:|" * len(NS))
    for k in scopes:
        name = f"All {k:,}" if k == len(arr) else f"Top {k:,}"
        print(f"| {name} | " + " | ".join(fmt(fn(arr[:k], n)[key]) for n in NS) + " |")


def write_figure_data(arr, quartiles):
    data = dict(
        inventory=INVENTORY_DATE,
        families=FAMILIES,
        size_quartiles_gb=[[round(q, 6) for q in quartiles[f]] for f in FAMILIES],
        fam=[FAMILIES.index(r["fam"]) for r in arr],
        granules=[min(r["g"], MAX_N) for r in arr],
        gb=[float(f"{r['gb']:.4g}") if r["gb"] > 0 else 0 for r in arr],
        use=[r["use"] for r in arr],
    )
    FIGURE_DATA.write_text(json.dumps(data, separators=(",", ":")))


def main():
    arr, quartiles = load()
    scopes = [100, 500, 1000, 2000, len(arr)]
    known = sum(1 for r in arr if r["gb"] > 0)
    print(f"{len(arr):,} array collections; granule size known for {known:,}")

    table("Terabytes opened", arr, scopes, in_region, "gb", terabytes)
    table("In region: executor", arr, scopes, in_region, "executor", dollars)
    table("In region: provider, requests", arr, scopes, in_region, "requests", dollars)
    table("In region: provider, storage tier", arr, scopes, in_region, "tier", dollars)
    table("Outside AWS: executor", arr, scopes, outside, "executor", dollars)
    table(
        "Outside AWS: provider, data transfer",
        arr,
        scopes,
        outside,
        "transfer",
        dollars,
    )

    i, o = in_region(arr, 5), outside(arr, 5)
    print("\nAll collections, N=5")
    print(
        f"  in region: executor {dollars(i['executor'])}, provider {dollars(i['requests'] + i['tier'])}"
    )
    print(
        f"  outside AWS: executor {dollars(o['executor'])}, provider {dollars(o['transfer'] + o['tier'])}"
    )

    tb = i["gb"] / 1000
    print("\nPer terabyte opened (all collections, N=5)")
    print(
        f"  in region: machine ${i['executor'] / tb:.2f}, requests ${i['requests'] / tb:.2f}, tier ${i['tier'] / tb:.0f}"
    )
    print(
        f"  outside AWS: machine ${(o['executor'] - o['disk']) / tb:.2f}, disk ${o['disk'] / tb:.0f}, "
        f"transfer ${o['transfer'] / tb:.0f}"
    )

    print("\nWith a 1 GB granule size limit")
    for k in (100, 1000, len(arr)):
        kept = [r for r in arr[:k] if r["e"] <= 1]
        for n in (2, 5):
            i, o = in_region(kept, n), outside(kept, n)
            print(
                f"  top {k:,}, N={n}: {len(kept):,} collections kept; tier {dollars(i['tier'])}; "
                f"outside AWS: executor {dollars(o['executor'])}, transfer {dollars(o['transfer'])}"
            )

    write_figure_data(arr, quartiles)
    print(f"\nwrote {FIGURE_DATA}")


if __name__ == "__main__":
    main()
