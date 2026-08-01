#!/usr/bin/env bash
#SBATCH -A m4411_g
#SBATCH -q regular
#SBATCH -C gpu
#SBATCH -N 1
#SBATCH --ntasks-per-node=1
#SBATCH -c 128
#SBATCH --gpus-per-task=4
#SBATCH --gpu-bind=none
#SBATCH --exclusive
#SBATCH -t 02:00:00
#SBATCH -J repart3
#SBATCH --array=0-161%24
#SBATCH -o /pscratch/sd/r/rchanani/LegionSolvers/scratch/profiles/paper_3rep_20260716/slurm/repart3_%A_%a.out
#SBATCH -e /pscratch/sd/r/rchanani/LegionSolvers/scratch/profiles/paper_3rep_20260716/slurm/repart3_%A_%a.err

set -euo pipefail

repo=/pscratch/sd/r/rchanani/LegionSolvers
root=${REPART3_OUT:-$repo/scratch/profiles/paper_3rep_20260716/repart_${SLURM_ARRAY_JOB_ID:-manual}}
mkdir -p "$root/tasks" "$repo/scratch/profiles/paper_3rep_20260716/slurm"
echo "$root" > "$repo/scratch/profiles/paper_3rep_20260716/latest_repart3_outdir"

module load PrgEnv-gnu || true
module load gcc-native/14 || true
module load cudatoolkit/12.9 || true
module load cmake/3.30.2 || true
module load craype-x86-milan || true
module load craype-accel-nvidia80 || true
module load craype-network-ofi || true

cd "$repo"
if [[ ! -x scratch/LegionSolversBuild/pm_a100_ofi_cuda_release/Test06CSRSolveCG ]]; then
  cmake --build scratch/LegionSolversBuild/pm_a100_ofi_cuda_release -j --target Test06CSRSolveCG
fi

intervals=(0 1 2 5 10 25 50 100 150 200 250 300 350 400 450 500 600 700 800 900 1000 1200 1400 1500 1600 1800 2000)
modes=(gpu cpu)
idx=${SLURM_ARRAY_TASK_ID:-0}
mode_idx=$(( idx % 2 ))
interval_idx=$(( (idx / 2) % ${#intervals[@]} ))
rep=$(( idx / (2 * ${#intervals[@]}) + 1 ))
mode=${modes[$mode_idx]}
rp=${intervals[$interval_idx]}
run_dir="$root/tasks/${mode}_rp${rp}_rep${rep}"
mkdir -p "$run_dir"
if [[ -s "$run_dir/result.csv" ]]; then
  echo "SKIP existing result $run_dir/result.csv"
  exit 0
fi

"$repo/repart" "--$mode" -n 100000000 -it 2000 -rp "$rp" --profile-dir "$run_dir" --cpus 128

extract_field() {
  local name=$1
  local log=$2
  awk -v name="$name" '
    /THROUGHPUT/ {
      for(i = 1; i <= NF; i++) {
        split($i, a, "=")
        if(a[1] == name) v = a[2]
      }
    }
    END { print v }
  ' "$log"
}

iter=$(extract_field iter_per_sec "$run_dir/${mode}.log")
seconds=$(extract_field seconds "$run_dir/${mode}.log")
mpoints=$(extract_field mpoints_per_sec "$run_dir/${mode}.log")
gnnz=$(extract_field gnnz_spmv_per_sec "$run_dir/${mode}.log")
if [[ -z "$iter" ]]; then
  echo "missing throughput in $run_dir/${mode}.log" >&2
  exit 1
fi

printf 'mode,rep,n,it,repartition_interval,seconds,iter_per_sec,mpoints_per_sec,gnnz_spmv_per_sec,profile,log\n' > "$run_dir/result.csv"
printf '%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s\n' \
  "$mode" "$rep" 100000000 2000 "$rp" "$seconds" "$iter" "$mpoints" "$gnnz" \
  "$run_dir/${mode}.gz" "$run_dir/${mode}.log" >> "$run_dir/result.csv"
echo "DONE mode=$mode rp=$rp rep=$rep iter_per_sec=$iter"
