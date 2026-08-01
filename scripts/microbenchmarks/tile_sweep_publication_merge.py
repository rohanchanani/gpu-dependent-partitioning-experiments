#!/usr/bin/env python3
import csv
import json
import sys
import time
from pathlib import Path

import tile_sweep_dense_axes as dense


def read_csv(path):
    if not path.exists() or path.stat().st_size == 0:
        return []
    with path.open(newline="") as f:
        return list(csv.DictReader(f))


def normalize_points(rows):
    normalized = []
    int_fields = {
        "global_index", "shard_id", "sparse_factor", "buffer_size", "repeat",
        "time_us", "d1", "d2", "num_nodes", "num_edges", "num_spaces",
        "num_pieces", "gpu_tiles", "gpu_oom_backoffs", "gpu_host_fallback",
        "gpu_input_rects", "gpu_scratch_bytes", "tile_rows_seen",
    }
    float_fields = {"time_ms"}
    for row in rows:
        out = dict(row)
        for key in int_fields:
            if out.get(key) not in (None, ""):
                out[key] = int(float(out[key]))
        for key in float_fields:
            if out.get(key) not in (None, ""):
                out[key] = float(out[key])
        normalized.append(out)
    return normalized


def main():
    if len(sys.argv) != 3:
        raise SystemExit(
            "usage: tile_sweep_publication_merge.py SHARDS_DIR OUT_DIR"
        )
    shards_dir = Path(sys.argv[1])
    out_dir = Path(sys.argv[2])
    out_dir.mkdir(parents=True, exist_ok=True)

    raw_rows = []
    point_rows = []
    failures = []
    shard_manifests = []
    for shard_dir in sorted(shards_dir.glob("shard_*")):
        raw_rows.extend(read_csv(shard_dir / "tile_sweep_publication_raw.csv"))
        point_rows.extend(read_csv(shard_dir / "tile_sweep_publication_points.csv"))
        failures.extend(read_csv(shard_dir / "tile_sweep_publication_failures.csv"))
        manifest_path = shard_dir / "manifest.json"
        if manifest_path.exists():
            shard_manifests.append(json.loads(manifest_path.read_text()))

    point_rows = normalize_points(point_rows)
    point_rows.sort(key=lambda r: int(r["global_index"]))
    raw_rows.sort(key=lambda r: int(r.get("global_index", -1)))
    failures.sort(key=lambda r: int(r.get("global_index", -1)) if r.get("global_index") else -1)

    all_summary = dense.summarize(point_rows, "all_buffers")
    log_summary = dense.summarize(point_rows, "log_axis", set(dense.LOG_BUFFERS))
    linear_summary = dense.summarize(point_rows, "linear_axis", set(dense.LINEAR_BUFFERS))

    dense.write_csv(out_dir / "tile_sweep_publication_raw.csv", raw_rows)
    dense.write_csv(out_dir / "tile_sweep_publication_points.csv", point_rows)
    dense.write_csv(out_dir / "tile_sweep_publication_failures.csv", failures)
    dense.write_csv(out_dir / "tile_sweep_publication_summary_all_buffers.csv", all_summary)
    dense.write_csv(out_dir / "tile_sweep_publication_summary_log_axis.csv", log_summary)
    dense.write_csv(out_dir / "tile_sweep_publication_summary_linear_axis.csv", linear_summary)

    manifest = {
        "created_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "shards_dir": str(shards_dir),
        "out_dir": str(out_dir),
        "num_shards": len(shard_manifests),
        "num_raw_rows": len(raw_rows),
        "num_point_rows": len(point_rows),
        "num_failures": len(failures),
        "num_summary_all_rows": len(all_summary),
        "num_summary_log_rows": len(log_summary),
        "num_summary_linear_rows": len(linear_summary),
        "buffers_log_axis": dense.LOG_BUFFERS,
        "buffers_linear_axis": dense.LINEAR_BUFFERS,
        "shard_manifests": shard_manifests,
        "outputs": {
            "raw": str(out_dir / "tile_sweep_publication_raw.csv"),
            "points": str(out_dir / "tile_sweep_publication_points.csv"),
            "failures": str(out_dir / "tile_sweep_publication_failures.csv"),
            "summary_all": str(out_dir / "tile_sweep_publication_summary_all_buffers.csv"),
            "summary_log_axis": str(out_dir / "tile_sweep_publication_summary_log_axis.csv"),
            "summary_linear_axis": str(out_dir / "tile_sweep_publication_summary_linear_axis.csv"),
        },
    }
    (out_dir / "manifest.json").write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n"
    )
    print(json.dumps(manifest, indent=2, sort_keys=True))
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
