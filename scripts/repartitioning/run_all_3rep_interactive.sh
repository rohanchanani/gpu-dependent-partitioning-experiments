#!/usr/bin/env bash
set -euo pipefail

if [[ -z "${SLURM_JOB_ID:-}" ]]; then
  echo "run this script inside a Slurm allocation" >&2
  exit 2
fi

stamp=${PAPER3_STAMP:-$(date +%Y%m%d_%H%M%S)}
nodes=${SLURM_NNODES:-4}
max_parallel=${PAPER3_MAX_PARALLEL:-$nodes}

realm=/pscratch/sd/r/rchanani/realm
solvers=/pscratch/sd/r/rchanani/LegionSolvers

micro_out="$realm/.local/paper_3rep_20260716/interactive_micro_${stamp}"
weak_out="$realm/.local/paper_3rep_20260716/interactive_weak_${stamp}"
repart_out="$solvers/scratch/profiles/paper_3rep_20260716/interactive_repart_${stamp}"

manifest="$realm/.local/paper_3rep_20260716/interactive_launch_${stamp}.env"
cat > "$manifest" <<MANIFEST
stamp=$stamp
slurm_job_id=$SLURM_JOB_ID
nodes=$nodes
max_parallel=$max_parallel
micro_out=$micro_out
weak_out=$weak_out
repart_out=$repart_out
MANIFEST
echo "$manifest" > "$realm/.local/paper_3rep_20260716/latest_interactive_launch_manifest"
cat "$manifest"

run_limited() {
  local max_jobs=$1
  shift
  while (( $(jobs -rp | wc -l) >= max_jobs )); do
    wait -n
  done
  "$@" &
}

echo "MICRO_START $(date --iso-8601=seconds)"
cd "$realm"
REALM_TILE_SWEEP_OUT="$micro_out" \
REALM_TILE_SWEEP_BUFFER_SET=log \
REALM_TILE_SWEEP_REPEATS=3 \
REALM_TILE_SWEEP_TIMEOUT=900 \
REALM_TILE_SWEEP_NOCHECK=1 \
.local/submit_tile_sweep_publication.sbatch
echo "MICRO_DONE $(date --iso-8601=seconds)"

echo "WEAK_START $(date --iso-8601=seconds)"
mkdir -p "$weak_out"
for idx in $(seq 0 35); do
  run_limited "$max_parallel" env WEAK3_OUT="$weak_out" SLURM_ARRAY_TASK_ID="$idx" \
    "$realm/.local/paper_3rep_20260716/weak_3rep_array.sbatch"
done
wait
python3 "$realm/.local/paper_3rep_20260716/merge_weak_3rep.py" "$weak_out" | tee "$weak_out/merge.log"
echo "WEAK_DONE $(date --iso-8601=seconds)"

echo "REPART_START $(date --iso-8601=seconds)"
mkdir -p "$repart_out"
for idx in $(seq 0 161); do
  run_limited "$max_parallel" env REPART3_OUT="$repart_out" SLURM_ARRAY_TASK_ID="$idx" \
    "$solvers/scratch/profiles/paper_3rep_20260716/scripts/repart_3rep_array.sbatch"
done
wait
python3 "$solvers/scratch/profiles/paper_3rep_20260716/scripts/merge_repart_3rep.py" "$repart_out" | tee "$repart_out/merge.log"
echo "REPART_DONE $(date --iso-8601=seconds)"
