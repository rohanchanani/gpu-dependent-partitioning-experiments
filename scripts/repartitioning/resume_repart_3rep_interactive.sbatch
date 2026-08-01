#!/usr/bin/env bash
#SBATCH -A m4411_g
#SBATCH -q interactive
#SBATCH -C gpu
#SBATCH -N 4
#SBATCH --ntasks-per-node=1
#SBATCH -c 128
#SBATCH --gpus-per-task=4
#SBATCH --gpu-bind=none
#SBATCH --exclusive
#SBATCH -t 03:00:00
#SBATCH -J repart3_fast
#SBATCH -o /pscratch/sd/r/rchanani/LegionSolvers/scratch/profiles/paper_3rep_20260716/slurm/repart3_fast_%j.out
#SBATCH -e /pscratch/sd/r/rchanani/LegionSolvers/scratch/profiles/paper_3rep_20260716/slurm/repart3_fast_%j.err

set -euo pipefail

out=${REPART3_OUT:-/pscratch/sd/r/rchanani/LegionSolvers/scratch/profiles/paper_3rep_20260716/interactive_repart_20260716_184000}
script=/pscratch/sd/r/rchanani/LegionSolvers/scratch/profiles/paper_3rep_20260716/scripts/repart_3rep_array.sbatch
merge=/pscratch/sd/r/rchanani/LegionSolvers/scratch/profiles/paper_3rep_20260716/scripts/merge_repart_3rep.py
max=${SLURM_NNODES:-4}

mkdir -p "$out"
echo "REPART3_OUT=$out"
echo "max_parallel=$max"

run_limited() {
  while (( $(jobs -rp | wc -l) >= max )); do
    wait -n
  done
  "$@" &
}

for idx in $(seq 0 161); do
  run_limited env REPART3_OUT="$out" SLURM_ARRAY_TASK_ID="$idx" "$script"
done

wait
python3 "$merge" "$out" | tee "$out/merge.log"
