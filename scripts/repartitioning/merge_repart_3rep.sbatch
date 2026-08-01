#!/usr/bin/env bash
#SBATCH -A m4411
#SBATCH -q regular
#SBATCH -C cpu
#SBATCH -N 1
#SBATCH -t 00:10:00
#SBATCH -J repart3_merge
#SBATCH -o /pscratch/sd/r/rchanani/LegionSolvers/scratch/profiles/paper_3rep_20260716/slurm/repart3_merge_%j.out
#SBATCH -e /pscratch/sd/r/rchanani/LegionSolvers/scratch/profiles/paper_3rep_20260716/slurm/repart3_merge_%j.err

set -euo pipefail

if [[ -z "${REPART3_OUT:-}" ]]; then
  echo "REPART3_OUT must be set" >&2
  exit 2
fi

python3 /pscratch/sd/r/rchanani/LegionSolvers/scratch/profiles/paper_3rep_20260716/scripts/merge_repart_3rep.py "$REPART3_OUT"
