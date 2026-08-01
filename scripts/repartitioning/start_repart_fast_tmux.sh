#!/usr/bin/env bash
set -euo pipefail

regular_array=${REGULAR_ARRAY_JOB:-56011583}
regular_merge=${REGULAR_MERGE_JOB:-56011584}
session=${REPART_FAST_SESSION:-repart3_fast_resume}
out=${REPART3_OUT:-/pscratch/sd/r/rchanani/LegionSolvers/scratch/profiles/paper_3rep_20260716/interactive_repart_20260716_184000}
resume=/pscratch/sd/r/rchanani/LegionSolvers/scratch/profiles/paper_3rep_20260716/scripts/resume_repart_3rep_interactive.sbatch
log=/pscratch/sd/r/rchanani/LegionSolvers/scratch/profiles/paper_3rep_20260716/slurm/repart3_fast_tmux.log

if tmux has-session -t "$session" 2>/dev/null; then
  echo "tmux session already exists: $session"
  exit 0
fi

scontrol hold "$regular_array" "$regular_merge" || true

tmux new-session -d -s "$session" bash -lc "
  set -euo pipefail
  exec > >(tee -a '$log') 2>&1
  echo FAST_START \$(date --iso-8601=seconds)
  if salloc --immediate=600 -A m4411_g -C gpu -q interactive -t 03:00:00 -N 4 --ntasks-per-node=1 -c 128 --gpus-per-task=4 --gpu-bind=none bash -lc 'REPART3_OUT=\"$out\" \"$resume\"'; then
    echo FAST_SUCCESS \$(date --iso-8601=seconds)
    scancel '$regular_array' '$regular_merge' || true
  else
    status=\$?
    echo FAST_FAILED status=\$status \$(date --iso-8601=seconds)
    scontrol release '$regular_array' '$regular_merge' || true
    exit \$status
  fi
"

echo "started tmux session $session"
echo "log $log"
