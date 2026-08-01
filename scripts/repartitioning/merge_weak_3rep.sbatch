#!/usr/bin/env bash
#SBATCH -A m4411
#SBATCH -q regular
#SBATCH -C cpu
#SBATCH -N 1
#SBATCH -t 00:10:00
#SBATCH -J weak3_merge
#SBATCH -o /pscratch/sd/r/rchanani/realm/.local/paper_3rep_20260716/weak_logs/weak3_merge_%j.out
#SBATCH -e /pscratch/sd/r/rchanani/realm/.local/paper_3rep_20260716/weak_logs/weak3_merge_%j.err

set -euo pipefail

if [[ -z "${WEAK3_OUT:-}" ]]; then
  echo "WEAK3_OUT must be set" >&2
  exit 2
fi

python3 /pscratch/sd/r/rchanani/realm/.local/paper_3rep_20260716/merge_weak_3rep.py "$WEAK3_OUT"
