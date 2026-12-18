"""Compare one machine with Lambda functions for the in-region run.

    python scripts/cost/lambda_estimates.py

Prints the figures for "One machine or many functions" in docs/design/cost.md.
"""

from _inputs import IN_MBPS, PARSE_S, VM_PER_H, load

GB_SECOND = 0.0000166667  # Lambda compute, x86
MEMORY_GB = 2.0
PER_REQUEST = 0.20 / 1e6
SCRATCH_GB_SECOND = 0.0000000309
SCRATCH_GB = 9.5  # billed above the free 512 MB of a 10 GB disk
MAX_DISK_GB = 10.0
TIMEOUT_S = 900
CONCURRENCY = 1000
START_S = 5.0  # assumed start-up time of one function


def granule_s(r):
    return r["e"] * 1000 / IN_MBPS + PARSE_S[r["fam"]]


def lambda_run(tasks):
    """Cost and elapsed seconds for functions that each run for ``tasks[i]`` seconds."""
    billed = sum(t + START_S for t in tasks)
    cost = billed * (MEMORY_GB * GB_SECOND + SCRATCH_GB * SCRATCH_GB_SECOND)
    cost += len(tasks) * PER_REQUEST
    elapsed = max(billed / CONCURRENCY, max(tasks) + START_S)
    return cost, elapsed


def main():
    arr, _ = load()
    limit = TIMEOUT_S - START_S
    too_long = sum(granule_s(r) > TIMEOUT_S for r in arr)
    too_big = sum(r["e"] > MAX_DISK_GB for r in arr)
    print(f"Granule too long for one function: {too_long} collections")
    print(f"Granule larger than the scratch disk: {too_big} collections")
    for k, n in [(1000, 5), (500, 25), (len(arr), 5), (len(arr), 25), (len(arr), 100)]:
        sub = arr[:k]
        fit = [r for r in sub if granule_s(r) <= limit]
        left_out = [r for r in sub if granule_s(r) > limit]
        machine_s = sum(min(n, r["g"]) * granule_s(r) for r in sub)
        # One function per collection, split where a collection exceeds the time limit.
        per_collection, split = [], 0
        for r in fit:
            each = granule_s(r)
            per_function = max(1, int(limit // each))
            left = min(n, r["g"])
            split += left > per_function
            while left > 0:
                take = min(per_function, left)
                per_collection.append(take * each)
                left -= take
        per_granule = [granule_s(r) for r in fit for _ in range(min(n, r["g"]))]
        cost_c, elapsed_c = lambda_run(per_collection)
        cost_g, elapsed_g = lambda_run(per_granule)
        left_out_h = sum(min(n, r["g"]) * granule_s(r) for r in left_out) / 3600
        print(f"\nTop {k:,}, N={n}")
        print(
            f"  one machine: {machine_s / 3600:,.1f} h, ${machine_s / 3600 * VM_PER_H:,.2f}"
        )
        print(
            f"  per collection: {len(per_collection):,} functions ({split} collections split), "
            f"{elapsed_c / 60:,.1f} min, ${cost_c:,.2f}"
        )
        print(
            f"  per granule: {len(per_granule):,} functions, "
            f"{elapsed_g / 60:,.1f} min, ${cost_g:,.2f}"
        )
        print(
            f"  left out of Lambda: {len(left_out)} collections, {left_out_h:,.1f} h on a machine"
        )
        print(f"  16 machines: {machine_s / 3600 / 16:,.1f} h")


if __name__ == "__main__":
    main()
