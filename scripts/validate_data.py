#!/usr/bin/env python3
import csv
from collections import Counter
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def read_csv(path):
    with path.open(newline="") as stream:
        return list(csv.DictReader(stream))


def require(condition, message):
    if not condition:
        raise SystemExit("validation failed: " + message)


def validate_microbenchmarks():
    final_rows = read_csv(ROOT / "data/final/microbenchmarks.csv")
    raw_rows = read_csv(
        ROOT / "data/raw/microbenchmarks/tile_sweep_publication_raw.csv"
    )
    failures = read_csv(
        ROOT / "data/raw/microbenchmarks/tile_sweep_publication_failures.csv"
    )
    require(len(final_rows) == 360, "expected 360 microbenchmark summary rows")
    require(len(raw_rows) == 1080, "expected 1080 microbenchmark raw rows")
    require(not failures, "microbenchmark failure table is not empty")
    require({r["op"] for r in final_rows} == {"image", "preimage"},
            "unexpected microbenchmark operation set")
    require({r["dimension"] for r in final_rows} == {"1d", "2d", "3d"},
            "unexpected microbenchmark dimension set")
    require({r["density"] for r in final_rows} == {"dense", "sparse"},
            "unexpected microbenchmark density set")
    require({int(r["num_repetitions"]) for r in final_rows} == {3},
            "microbenchmark summaries are not all three-repetition medians")


def validate_weak_scaling():
    rows = read_csv(ROOT / "data/final/weak_scaling_raw.csv")
    require(len(rows) == 36, "expected 36 weak-scaling rows")
    counts = Counter((r["app"], int(r["p"])) for r in rows)
    expected = {(app, p): 3 for app in ("circuit", "pennant", "miniaero")
                for p in range(1, 5)}
    require(counts == expected, "weak-scaling matrix is incomplete")


def validate_repartitioning():
    final_rows = read_csv(ROOT / "data/final/repartitioning.csv")
    raw_rows = read_csv(ROOT / "data/raw/repartitioning/repartitioning_raw.csv")
    require(len(final_rows) == 27, "expected 27 repartitioning summary rows")
    require(len(raw_rows) == 162, "expected 162 repartitioning raw rows")
    counts = Counter((r["mode"], int(r["repartition_interval"]))
                     for r in raw_rows)
    require(set(counts.values()) == {3},
            "repartitioning points do not all have three repetitions")
    require(len(counts) == 54, "repartitioning matrix is incomplete")


def main():
    validate_microbenchmarks()
    validate_weak_scaling()
    validate_repartitioning()
    print("validated final and raw data for all three experiments")


if __name__ == "__main__":
    main()
