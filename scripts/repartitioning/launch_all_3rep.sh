#!/usr/bin/env bash
set -euo pipefail

stamp=$(date +%Y%m%d_%H%M%S)

realm=/pscratch/sd/r/rchanani/realm
solvers=/pscratch/sd/r/rchanani/LegionSolvers

micro_out="$realm/.local/paper_3rep_20260716/micro_${stamp}"
weak_out="$realm/.local/paper_3rep_20260716/weak_${stamp}"
repart_out="$solvers/scratch/profiles/paper_3rep_20260716/repart_${stamp}"

mkdir -p \
  "$realm/.local/paper_3rep_20260716/weak_logs" \
  "$solvers/scratch/profiles/paper_3rep_20260716/slurm"

cd "$realm"
micro_job=$(sbatch --parsable \
  --export=ALL,REALM_TILE_SWEEP_OUT="$micro_out",REALM_TILE_SWEEP_BUFFER_SET=log,REALM_TILE_SWEEP_REPEATS=3,REALM_TILE_SWEEP_TIMEOUT=900,REALM_TILE_SWEEP_NOCHECK=1 \
  .local/submit_tile_sweep_publication.sbatch)

weak_job=$(sbatch --parsable \
  --export=ALL,WEAK3_OUT="$weak_out" \
  .local/paper_3rep_20260716/weak_3rep_array.sbatch)
weak_merge_job=$(sbatch --parsable \
  --dependency=afterok:"$weak_job" \
  --export=ALL,WEAK3_OUT="$weak_out" \
  .local/paper_3rep_20260716/merge_weak_3rep.sbatch)

cd "$solvers"
repart_job=$(sbatch --parsable \
  --export=ALL,REPART3_OUT="$repart_out" \
  scratch/profiles/paper_3rep_20260716/scripts/repart_3rep_array.sbatch)
repart_merge_job=$(sbatch --parsable \
  --dependency=afterok:"$repart_job" \
  --export=ALL,REPART3_OUT="$repart_out" \
  scratch/profiles/paper_3rep_20260716/scripts/merge_repart_3rep.sbatch)

manifest="$realm/.local/paper_3rep_20260716/launch_${stamp}.env"
cat > "$manifest" <<MANIFEST
stamp=$stamp
micro_job=$micro_job
micro_out=$micro_out
weak_job=$weak_job
weak_merge_job=$weak_merge_job
weak_out=$weak_out
repart_job=$repart_job
repart_merge_job=$repart_merge_job
repart_out=$repart_out
MANIFEST

echo "$manifest" > "$realm/.local/paper_3rep_20260716/latest_launch_manifest"
cat "$manifest"
