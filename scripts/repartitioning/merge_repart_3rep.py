#!/usr/bin/env python3
import csv
import json
import statistics
import sys
import time
from pathlib import Path

if len(sys.argv) != 2:
    raise SystemExit("usage: merge_repart_3rep.py OUT_DIR")

out = Path(sys.argv[1])
rows = []
for path in sorted((out / "tasks").glob("*_rp*_rep*/result.csv")):
    with path.open(newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            row["source_file"] = str(path)
            rows.append(row)

if not rows:
    raise SystemExit("no repart result rows found")

raw_fields = list(rows[0].keys())
with (out / "repartitioning_raw.csv").open("w", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=raw_fields)
    writer.writeheader()
    writer.writerows(rows)

summary = []
for rp in sorted({int(row["repartition_interval"]) for row in rows}):
    out_row = {"repartition_interval": rp}
    for mode in ["gpu", "cpu"]:
        vals = [
            float(row["iter_per_sec"])
            for row in rows
            if int(row["repartition_interval"]) == rp and row["mode"] == mode
        ]
        if len(vals) != 3:
            raise SystemExit(f"expected 3 {mode} rows for rp={rp}, got {len(vals)}")
        out_row[mode] = statistics.median(vals)
        out_row[f"{mode}_min"] = min(vals)
        out_row[f"{mode}_max"] = max(vals)
    summary.append(out_row)

with (out / "repartitioning.csv").open("w", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=["repartition_interval", "gpu", "cpu"])
    writer.writeheader()
    writer.writerows(
        {
            "repartition_interval": row["repartition_interval"],
            "gpu": row["gpu"],
            "cpu": row["cpu"],
        }
        for row in summary
    )

summary_fields = [
    "repartition_interval",
    "gpu",
    "gpu_min",
    "gpu_max",
    "cpu",
    "cpu_min",
    "cpu_max",
]
with (out / "repartitioning_summary_with_ranges.csv").open("w", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=summary_fields)
    writer.writeheader()
    writer.writerows(summary)

manifest = {
    "created_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
    "out_dir": str(out),
    "raw_rows": len(rows),
    "summary_rows": len(summary),
    "methodology": "median/min/max of 3 independent executions per interval and backend",
}
(out / "manifest.json").write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n")
print(json.dumps(manifest, indent=2, sort_keys=True))
