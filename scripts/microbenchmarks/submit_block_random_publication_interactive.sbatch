#!/usr/bin/env bash
#SBATCH -A m4411_g
#SBATCH -q interactive
#SBATCH -C gpu
#SBATCH -N 4
#SBATCH --ntasks-per-node=1
#SBATCH -c 64
#SBATCH --gpus-per-task=1
#SBATCH --gpu-bind=none
#SBATCH --exclusive
#SBATCH -t 04:00:00
#SBATCH -J realm_blk_pub_int
#SBATCH -o /pscratch/sd/r/rchanani/realm/.local/realm_blk_pub_int_%j.out
#SBATCH -e /pscratch/sd/r/rchanani/realm/.local/realm_blk_pub_int_%j.err

set -euo pipefail

repo=/pscratch/sd/r/rchanani/realm
cd "$repo"

nodes="${SLURM_NNODES}"
run_id="tile_sweep_publication_block_random_interactive_${SLURM_JOB_ID}_$(date +%Y%m%d_%H%M%S)"
out="${REALM_TILE_SWEEP_OUT:-$repo/.local/$run_id}"
shards="$out/shards"
mkdir -p "$shards"
echo "$out" > "$repo/.local/latest_tile_sweep_publication_block_random_interactive_outdir"

echo "run_start=$(date --iso-8601=seconds)"
echo "job_id=${SLURM_JOB_ID}"
echo "nodes=${nodes}"
echo "out=${out}"
echo "nodelist=${SLURM_JOB_NODELIST}"

cmake --build build_pm_deppart --target benchmark -j
python3 -m py_compile \
  .local/tile_sweep_dense_axes.py \
  .local/tile_sweep_publication_shard.py \
  .local/tile_sweep_publication_merge.py

for shard in $(seq 0 $((nodes - 1))); do
  shard_dir="$shards/shard_${shard}"
  mkdir -p "$shard_dir"
  echo "launch_shard=${shard} shard_dir=${shard_dir}"
  srun --exclusive -N 1 -n 1 --ntasks-per-node=1 \
    -c 64 --cpu-bind=cores --gpus-per-task=1 --gpu-bind=none \
    bash -lc "cd '$repo' && export REALM_TILE_SWEEP_OUT='$shard_dir' REALM_TILE_SWEEP_SHARD_ID='$shard' REALM_TILE_SWEEP_TOTAL_SHARDS='$nodes' REALM_TILE_SWEEP_REPEATS='3' REALM_TILE_SWEEP_TIMEOUT='1800' REALM_TILE_SWEEP_NOCHECK='1' REALM_TILE_SWEEP_FSIZE='8192' REALM_TILE_SWEEP_HPOOL='256' REALM_TILE_SWEEP_BUFFER_SET='log' REALM_TILE_SWEEP_BLOCK_VOLUME='1024' CUDA_VISIBLE_DEVICES='0'; python3 .local/tile_sweep_publication_shard.py" \
    > "$out/shard_${shard}.log" 2>&1 &
done

status=0
for job in $(jobs -p); do
  wait "$job" || status=1
done

python3 .local/tile_sweep_publication_merge.py "$shards" "$out" | tee "$out/merge.log"
echo "run_end=$(date --iso-8601=seconds)"
exit "$status"
