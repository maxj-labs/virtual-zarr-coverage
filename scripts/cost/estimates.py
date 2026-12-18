"""Print the tables in docs/design/cost.md and write the data for its figure.

    python scripts/cost/estimates.py

Reads scripts/cost/data/collections.csv. Writes
docs/design/assets/cost-data.json, which docs/javascripts/cost-explorer.js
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

FIGURE_DATA = Path(__file__).resolve().parents[2] / "docs/design/assets/cost-data.json"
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


def hours_text(x):
    return f"{x:,.1f}" if x < 10 else f"{x:,.0f}"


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

    table("Granules opened", arr, scopes, in_region, "granules", lambda x: f"{x:,}")
    table("In region: hours", arr, scopes, in_region, "hours", hours_text)
    table("In region: executor", arr, scopes, in_region, "executor", dollars)
    table("In region: provider, requests", arr, scopes, in_region, "requests", dollars)
    table("In region: provider, storage tier", arr, scopes, in_region, "tier", dollars)
    table("Outside AWS: gigabytes", arr, scopes, outside, "gb", lambda x: f"{x:,.0f}")
    table("Outside AWS: hours", arr, scopes, outside, "hours", hours_text)
    table("Outside AWS: executor", arr, scopes, outside, "executor", dollars)
    table(
        "Outside AWS: provider, data transfer",
        arr,
        scopes,
        outside,
        "transfer",
        dollars,
    )

    c = in_region(arr, 5)
    print(
        f"\nIn region, all, N=5: parse {c['parse_h']:.1f} h, transfer {c['transfer_h']:.1f} h"
    )
    c = outside(arr, 5)
    print(
        f"Outside AWS, all, N=5: disk ${c['disk']:,.0f} of executor ${c['executor']:,.0f}; "
        f"provider at $0.05 per GB: ${c['gb'] * 0.05:,.0f}"
    )

    print("\nWith a 1 GB granule size limit")
    for k in (100, 1000, len(arr)):
        kept = [r for r in arr[:k] if r["e"] <= 1]
        for n in (2, 5):
            o, i = outside(kept, n), in_region(kept, n)
            print(
                f"  top {k:,}, N={n}: {len(kept):,} collections kept; outside {o['gb']:,.0f} GB, "
                f"{hours_text(o['hours'])} h, executor {dollars(o['executor'])}, "
                f"transfer {dollars(o['transfer'])}, tier {dollars(o['tier'])}; "
                f"in region {hours_text(i['hours'])} h"
            )

    write_figure_data(arr, quartiles)
    print(f"\nwrote {FIGURE_DATA}")


if __name__ == "__main__":
    main()
