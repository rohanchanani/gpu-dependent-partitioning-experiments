#!/usr/bin/env python3
import json
import os
import subprocess
import sys
import time
from pathlib import Path

import tile_sweep_dense_axes as dense


def build_tasks(binary):
    dims = [
        ("1d", "1", "1", "1000000", "1000000"),
        ("2d", "2", "2", "1000", "1000"),
        ("3d", "3", "3", "100", "100"),
    ]
    densities = [
        ("dense", "1"),
        ("sparse", "5"),
    ]
    buffer_set = os.environ.get("REALM_TILE_SWEEP_BUFFER_SET", "all")
    if buffer_set == "log":
        buffers = list(dense.LOG_BUFFERS)
    elif buffer_set == "linear":
        buffers = list(dense.LINEAR_BUFFERS)
    elif buffer_set == "all":
        buffers = sorted(set(dense.LOG_BUFFERS) | set(dense.LINEAR_BUFFERS))
    else:
        raise SystemExit("unknown REALM_TILE_SWEEP_BUFFER_SET=" + buffer_set)
    ops = ["image", "preimage"]
    all_policies = [
        ("cpu_source", [], "cpu_us"),
        ("gpu_source", ["-dp:noisectopt"], "gpu_us"),
    ]
    source_filter = os.environ.get("REALM_TILE_SWEEP_SOURCE_FILTER", "all")
    if source_filter == "all":
        policies = all_policies
    else:
        policies = [p for p in all_policies if p[0] == source_filter]
        if not policies:
            raise SystemExit("unknown REALM_TILE_SWEEP_SOURCE_FILTER=" + source_filter)
    repeats = int(os.environ.get("REALM_TILE_SWEEP_REPEATS", "5"))
    include_nocheck = os.environ.get("REALM_TILE_SWEEP_NOCHECK", "1") != "0"

    base = [
        str(binary),
        "-ll:gpu", "1",
        "-ll:cpu", "1",
        "-ll:fsize", os.environ.get("REALM_TILE_SWEEP_FSIZE", "8192"),
        "-dp:workers", "1",
        "-dp:hpool", os.environ.get("REALM_TILE_SWEEP_HPOOL", "256"),
    ]
    if include_nocheck:
        base.append("-nocheck")
    base.extend(["-block_random", "-block_volume", os.environ.get("REALM_TILE_SWEEP_BLOCK_VOLUME", "1024")])

    tasks = []
    for repeat in range(1, repeats + 1):
        for op in ops:
            for dim_name, d1, d2, n, e in dims:
                for density, sparse_factor in densities:
                    for buffer_size in buffers:
                        op_args = [
                            "-d1", d1,
                            "-d2", d2,
                            op,
                            "-n", n,
                            "-e", e,
                            "-p", "1",
                            "-s", "4",
                            "-f", sparse_factor,
                            "-b", str(buffer_size),
                        ]
                        for timing_source, extra, selected_field in policies:
                            tasks.append({
                                "repeat": repeat,
                                "op": op,
                                "dimension": dim_name,
                                "d1": d1,
                                "d2": d2,
                                "num_nodes": n,
                                "num_edges": e,
                                "density": density,
                                "sparse_factor": sparse_factor,
                                "buffer_size": buffer_size,
                                "timing_source": timing_source,
                                "selected_field": selected_field,
                                "field_mode": "block_random",
                                "block_volume": int(os.environ.get("REALM_TILE_SWEEP_BLOCK_VOLUME", "1024")),
                                "cmd": base + extra + op_args,
                            })
    return tasks, {
        "base_flags": base[1:],
        "dims": dims,
        "densities": densities,
        "buffers_all": buffers,
        "buffers_log_axis": dense.LOG_BUFFERS,
        "buffers_linear_axis": dense.LINEAR_BUFFERS,
        "buffer_set": buffer_set,
        "field_mode": "block_random",
        "block_volume": int(os.environ.get("REALM_TILE_SWEEP_BLOCK_VOLUME", "1024")),
        "ops": ops,
        "source_filter": source_filter,
        "repeats": repeats,
    }


def main():
    repo = Path.cwd()
    out_dir = Path(os.environ["REALM_TILE_SWEEP_OUT"])
    out_dir.mkdir(parents=True, exist_ok=True)

    shard_id = int(os.environ["REALM_TILE_SWEEP_SHARD_ID"])
    total_shards = int(os.environ["REALM_TILE_SWEEP_TOTAL_SHARDS"])
    timeout = int(os.environ.get("REALM_TILE_SWEEP_TIMEOUT", "900"))
    binary = repo / "build_pm_deppart" / "tests" / "benchmark"
    if not binary.exists():
        raise SystemExit("missing benchmark binary: " + str(binary))

    tasks, config = build_tasks(binary)
    selected = [
        (idx, task) for idx, task in enumerate(tasks)
        if (idx % total_shards) == shard_id
    ]

    raw_rows = []
    point_rows = []
    failures = []

    print(
        "SHARD_START shard_id=%d total_shards=%d selected=%d total=%d host=%s"
        % (shard_id, total_shards, len(selected), len(tasks), os.uname().nodename),
        flush=True,
    )

    for idx, task in selected:
        print(
            "RUN global_index=%d repeat=%d op=%s dim=%s density=%s b=%s source=%s"
            % (
                idx, task["repeat"], task["op"], task["dimension"],
                task["density"], task["buffer_size"], task["timing_source"],
            ),
            flush=True,
        )
        try:
            rc, elapsed, output, parsed, tile, all_tiles = dense.run_one(
                task["cmd"], timeout
            )
        except subprocess.TimeoutExpired as exc:
            failures.append({
                "experiment": "tile_sweep_publication",
                "global_index": idx,
                "shard_id": shard_id,
                "op": task["op"],
                "dimension": task["dimension"],
                "density": task["density"],
                "sparse_factor": task["sparse_factor"],
                "buffer_size": task["buffer_size"],
                "repeat": task["repeat"],
                "timing_source": task["timing_source"],
                "field_mode": task.get("field_mode"),
                "block_volume": task.get("block_volume"),
                "rc": "timeout",
                "elapsed_s": timeout,
                "cmd": " ".join(task["cmd"]),
                "output_tail": (exc.stdout or "")[-4000:],
            })
            continue

        raw = {
            "experiment": "tile_sweep_publication",
            "global_index": idx,
            "shard_id": shard_id,
            "op": task["op"],
            "dimension": task["dimension"],
            "density": task["density"],
            "sparse_factor": task["sparse_factor"],
            "buffer_size": task["buffer_size"],
            "repeat": task["repeat"],
            "timing_source": task["timing_source"],
            "selected_field": task["selected_field"],
            "field_mode": task.get("field_mode"),
            "block_volume": task.get("block_volume"),
            "field_mode": task.get("field_mode"),
            "block_volume": task.get("block_volume"),
            "rc": rc,
            "elapsed_s": "%.6f" % elapsed,
            "cmd": " ".join(task["cmd"]),
            "result_json": json.dumps(parsed or {}, sort_keys=True),
            "tile_json": json.dumps(tile or {}, sort_keys=True),
            "tile_rows_seen": len(all_tiles),
        }
        if parsed:
            raw.update(parsed)
        if tile:
            raw.update(tile)
        raw_rows.append(raw)

        if rc != 0 or not parsed or task["selected_field"] not in parsed:
            failures.append({
                "experiment": "tile_sweep_publication",
                "global_index": idx,
                "shard_id": shard_id,
                "op": task["op"],
                "dimension": task["dimension"],
                "density": task["density"],
                "sparse_factor": task["sparse_factor"],
                "buffer_size": task["buffer_size"],
                "repeat": task["repeat"],
                "timing_source": task["timing_source"],
                "field_mode": task.get("field_mode"),
                "block_volume": task.get("block_volume"),
                "rc": rc,
                "elapsed_s": "%.6f" % elapsed,
                "cmd": " ".join(task["cmd"]),
                "output_tail": output[-4000:],
            })
            continue

        time_us = int(parsed[task["selected_field"]])
        point = {
            "experiment": "tile_sweep_publication",
            "global_index": idx,
            "shard_id": shard_id,
            "op": task["op"],
            "dimension": task["dimension"],
            "density": task["density"],
            "sparse_factor": dense.numeric(task["sparse_factor"]),
            "buffer_size": dense.numeric(task["buffer_size"]),
            "repeat": task["repeat"],
            "timing_source": task["timing_source"],
            "selected_field": task["selected_field"],
            "field_mode": task.get("field_mode"),
            "block_volume": task.get("block_volume"),
            "time_us": time_us,
            "time_ms": time_us / 1000.0,
            "d1": dense.numeric(parsed.get("d1")),
            "d2": dense.numeric(parsed.get("d2")),
            "num_nodes": dense.numeric(parsed.get("num_nodes")),
            "num_edges": dense.numeric(parsed.get("num_edges")),
            "num_spaces": dense.numeric(parsed.get("num_spaces")),
            "num_pieces": dense.numeric(parsed.get("num_pieces")),
        }
        if task["timing_source"] == "gpu_source" and tile:
            for key in [
                "gpu_tiles", "gpu_oom_backoffs", "gpu_host_fallback",
                "gpu_input_rects", "gpu_scratch_bytes",
            ]:
                point[key] = dense.numeric(tile.get(key))
            point["tile_rows_seen"] = len(all_tiles)
        point_rows.append(point)

    dense.write_csv(out_dir / "tile_sweep_publication_raw.csv", raw_rows)
    dense.write_csv(out_dir / "tile_sweep_publication_points.csv", point_rows)
    dense.write_csv(out_dir / "tile_sweep_publication_failures.csv", failures)
    manifest = {
        "created_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "repo": str(repo),
        "binary": str(binary),
        "host": os.uname().nodename,
        "shard_id": shard_id,
        "total_shards": total_shards,
        "selected_task_count": len(selected),
        "total_task_count": len(tasks),
        "num_raw_rows": len(raw_rows),
        "num_point_rows": len(point_rows),
        "num_failures": len(failures),
        "timeout_s": timeout,
        "config": config,
        "policy": {
            "cpu_source": "normal run, use cpu_us",
            "gpu_source": "-dp:noisectopt run, use gpu_us",
            "parallelism": "one serial shard per full Perlmutter GPU node",
            "tile_join": "last TILE row before RESULT; tile counters retained on gpu_source rows",
        },
    }
    (out_dir / "manifest.json").write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n"
    )
    print(json.dumps(manifest, indent=2, sort_keys=True), flush=True)
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
