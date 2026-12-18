"""Join the CMR inventory to CMR usage counts.

    python scripts/cost/join_inputs.py cmr_cloud_inventory.csv usage_metrics.json

Writes scripts/cost/data/collections.csv, the input to estimates.py and
lambda_estimates.py. See README.md for where the two source files come from.
"""

import csv
import json
import sys
from pathlib import Path

OUT = Path(__file__).resolve().parent / "data" / "collections.csv"
FIELDS = [
    "concept_id",
    "short_name",
    "version",
    "provider",
    "format_family",
    "granules",
    "gb_per_granule",
    "size_source",
    "access_count",
]


def main(inventory_path: str, usage_path: str) -> None:
    usage: dict[tuple[str, str], int] = {}
    for entry in json.load(open(usage_path)):
        key = (entry["short-name"], str(entry.get("version", "N/A")))
        usage[key] = usage.get(key, 0) + int(entry["access-count"])
    with open(inventory_path, newline="") as src, open(OUT, "w", newline="") as dst:
        writer = csv.DictWriter(dst, fieldnames=FIELDS, lineterminator="\n")
        writer.writeheader()
        for row in csv.DictReader(src):
            out = {name: row.get(name, "") for name in FIELDS}
            out["granules"] = int(float(row["granules"] or 0))
            out["access_count"] = usage.get((row["short_name"], row["version"]), 0)
            writer.writerow(out)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
