# GPU Dependent Partitioning Experiments, Data, and Figures

This artifact contains the exact final data used in the paper, the Perlmutter
collection scripts, the aggregation scripts, plotting scripts, and build/run
provenance. It is artifact A3 in the paper's Artifact Description and depends
on the modified runtime in A1 and the modified LegionSolvers application in A2.

## Final Paper Data

- `data/final/microbenchmarks.csv`: graph-ready image/preimage buffer sweeps.
- `data/final/weak_scaling_raw.csv`: three independent runs for Circuit,
  PENNANT, and MiniAero at `p = 1, 2, 3, 4`.
- `data/final/repartitioning.csv`: graph-ready median throughput for 27
  repartition intervals.

All plotted points use the median of three independent executions. The raw
measurements, min/max summaries, and collection manifests are under
`data/raw/`.

## Validate the Package

```bash
python3 scripts/validate_data.py
shasum -a 256 -c CHECKSUMS.sha256
```

The validator checks the expected experiment matrix, repetition counts, and
the relationship between raw and graph-ready data.

## Reproduce the Figures

```bash
python3 -m pip install -r requirements.txt
./scripts/plotting/reproduce_figures.sh
```

The scripts write PNG and PDF figures to `figures/`.

## Collection Scripts

### Microbenchmarks

`scripts/microbenchmarks/submit_block_random_publication_interactive.sbatch`
is the final four-node launch shape. Each node runs one serial shard with one
A100 visible. The full matrix contains:

- operations: image and preimage
- dimensions: 1D->1D, 2D->2D, and 3D->3D
- one million field elements in every dimension
- dense (`-f 1`) and 5% sparse (`-f 5`) spaces
- buffer values: 1, 2, 3, 4, 5, 7, 10, 15, 20, 25, 30, 40, 50, 75, 100
- block-random point fields with block volume 1024
- three repetitions

CPU values come from the normal intersection-optimized run's `cpu_us`; GPU
values come from the `-dp:noisectopt` run's `gpu_us`. The final collection used
`-nocheck`, `-dp:workers 1`, `-dp:hpool 256`, and one GPU per process. Tile,
retry, fallback, and scratch counters are retained for GPU rows.

### Application-Derived Weak Scaling

The final collection evaluates Circuit, PENNANT, and MiniAero at one through
four pieces/GPUs on one Perlmutter node. Every point has three repetitions,
uses `-buffer 100`, and sets the number of utility processors and dependent-
partitioning workers equal to `p`. CPU values use `cpu_us` from the default
intersection-optimized run; GPU values use `gpu_us` from the
`-dp:noisectopt` run.

### Dynamic Repartitioning

The final array contains 27 intervals, two dependent-partitioning backends,
and three repetitions, yielding 162 runs. The solver uses four GPUs in both
backend modes. See A2 for the application source and timing contract.

## Evaluated Platform

NERSC Perlmutter GPU nodes: AMD EPYC 7763 CPU, four NVIDIA A100 40 GB GPUs per
node, NVIDIA HPC SDK 25.5 CUDA 12.9. The exact source revisions and CMake caches
are under `provenance/` and in A1/A2.

One timestamped, substantial incremental rebuild of the Realm benchmark took
4 minutes 34 seconds with `-j 8` on a Perlmutter GPU node. This is not a clean
source-build measurement; the command, timestamps, compiled units, and limits
of the evidence are recorded in
`provenance/perlmutter_build_duration_evidence.md`.

## License

Apache License 2.0. Final CSV data, artifact scripts, and documentation in this
archive are released under that license; copied upstream material retains its
original notices.
