#!/usr/bin/env bash
#SBATCH -A m4411_g
#SBATCH -q regular
#SBATCH -C gpu
#SBATCH -N 1
#SBATCH --ntasks-per-node=1
#SBATCH -c 64
#SBATCH --gpus-per-task=4
#SBATCH --gpu-bind=none
#SBATCH --exclusive
#SBATCH -t 01:00:00
#SBATCH -J weak3
#SBATCH --array=0-35%12
#SBATCH -o /pscratch/sd/r/rchanani/realm/.local/paper_3rep_20260716/weak_logs/weak3_%A_%a.out
#SBATCH -e /pscratch/sd/r/rchanani/realm/.local/paper_3rep_20260716/weak_logs/weak3_%A_%a.err

set -euo pipefail
repo=/pscratch/sd/r/rchanani/realm
out=${WEAK3_OUT:-$repo/.local/paper_3rep_20260716/weak_scaling_${SLURM_ARRAY_JOB_ID:-manual}}
log_dir="$out/logs"
task_dir="$out/tasks"
mkdir -p "$log_dir" "$task_dir" "$repo/.local/paper_3rep_20260716/weak_logs"
echo "$out" > "$repo/.local/paper_3rep_20260716/latest_weak3_outdir"

module load PrgEnv-gnu || true
module load gcc-native/14 || true
module load cudatoolkit/12.9 || true
module load cmake/3.30.2 || true
module load craype-x86-milan || true
module load craype-accel-nvidia80 || true
module load craype-network-ofi || true

cd "$repo"
benchmark="$repo/build_pm_deppart/tests/benchmark"
if [[ ! -x "$benchmark" ]]; then
  cmake --build "$repo/build_pm_deppart" --target benchmark -j
fi

apps=(circuit pennant miniaero)
idx=${SLURM_ARRAY_TASK_ID:-0}
app_idx=$(( idx / 12 ))
rem=$(( idx % 12 ))
rep=$(( rem / 4 + 1 ))
p=$(( rem % 4 + 1 ))
app=${apps[$app_idx]}

ll_fsize=32000
ll_csize=32768
ll_zsize=4096
srun_args=(srun -N 1 -n 1 --ntasks-per-node=1 --cpus-per-task=64 --hint=nomultithread --gpus-per-task=4 --gpu-bind=none --cpu-bind=cores --exclusive)

extract_result_value() {
  local key=$1 log=$2
  awk -F, -v key="$key" '/^RESULT,/ { for(i=1;i<=NF;i++){ split($i,a,"="); if(a[1]==key){ print a[2]; exit } } }' "$log"
}

speedup() { awk -v cpu="$1" -v gpu="$2" 'BEGIN { printf "%.6f", cpu / gpu }'; }

run_benchmark() {
  local mode=$1; shift
  local log="$log_dir/${app}_${mode}_p${p}_rep${rep}.log"
  local cmd=("$benchmark" "$app" "$@" -dp:workers "$p")
  if [[ "$mode" == noisect ]]; then cmd+=(-dp:noisectopt); fi
  cmd+=(-ll:gpu "$p" -ll:util "$p" -ll:fsize "$ll_fsize" -ll:csize "$ll_csize" -ll:zsize "$ll_zsize")
  printf 'command:' > "$log"; printf ' %q' "${cmd[@]}" >> "$log"; printf '\n' >> "$log"
  "${srun_args[@]}" "${cmd[@]}" >> "$log" 2>&1
  grep -q '^RESULT,' "$log"
  printf '%s\n' "$log"
}

case "$app" in
  circuit)
    num_nodes=$p
    num_edges=$((4500000 * p))
    num_pieces=$p
    field_instance_size=4500000
    isect_log=$(run_benchmark isect -n "$num_nodes" -e "$num_edges" -p "$num_pieces" -buffer 100)
    noisect_log=$(run_benchmark noisect -n "$num_nodes" -e "$num_edges" -p "$num_pieces" -buffer 100)
    gpu_us=$(extract_result_value gpu_us "$noisect_log")
    cpu_us=$(extract_result_value cpu_us "$isect_log")
    gpu_isect_us=$(extract_result_value gpu_us "$isect_log")
    cpu_noisect_us=$(extract_result_value cpu_us "$noisect_log")
    row_file="$task_dir/${app}_p${p}_rep${rep}.csv"
    printf 'app,p,rep,ll_gpu,ll_util,dp_workers,num_nodes,num_edges,num_pieces,field_instance_size,gpu_us,cpu_us,gpu_noisect_us,cpu_isect_us,gpu_isect_us,cpu_noisect_us,speedup\n' > "$row_file"
    printf '%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s\n' \
      "$app" "$p" "$rep" "$p" "$p" "$p" "$num_nodes" "$num_edges" "$num_pieces" "$field_instance_size" \
      "$gpu_us" "$cpu_us" "$gpu_us" "$cpu_us" "$gpu_isect_us" "$cpu_noisect_us" "$(speedup "$cpu_us" "$gpu_us")" >> "$row_file"
    ;;
  pennant)
    nzx=$((675 * p)); nzy=2096; numpcx=$p; numpcy=1; field_instance_size=$((4 * 675 * 2096))
    isect_log=$(run_benchmark isect -nzx "$nzx" -nzy "$nzy" -p "$p" -buffer 100)
    noisect_log=$(run_benchmark noisect -nzx "$nzx" -nzy "$nzy" -p "$p" -buffer 100)
    gpu_us=$(extract_result_value gpu_us "$noisect_log")
    cpu_us=$(extract_result_value cpu_us "$isect_log")
    gpu_isect_us=$(extract_result_value gpu_us "$isect_log")
    cpu_noisect_us=$(extract_result_value cpu_us "$noisect_log")
    num_zones=$(extract_result_value num_zones "$isect_log")
    num_sides=$(extract_result_value num_sides "$isect_log")
    num_points=$(extract_result_value num_points "$isect_log")
    row_file="$task_dir/${app}_p${p}_rep${rep}.csv"
    printf 'app,p,rep,ll_gpu,ll_util,dp_workers,nzx,nzy,numpcx,numpcy,num_zones,num_sides,num_points,field_instance_size,gpu_us,cpu_us,gpu_noisect_us,cpu_isect_us,gpu_isect_us,cpu_noisect_us,speedup\n' > "$row_file"
    printf '%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s\n' \
      "$app" "$p" "$rep" "$p" "$p" "$p" "$nzx" "$nzy" "$numpcx" "$numpcy" "$num_zones" "$num_sides" "$num_points" "$field_instance_size" \
      "$gpu_us" "$cpu_us" "$gpu_us" "$cpu_us" "$gpu_isect_us" "$cpu_noisect_us" "$(speedup "$cpu_us" "$gpu_us")" >> "$row_file"
    ;;
  miniaero)
    gx=$p; gy=1202; gz=1202; bx=$p; by=1; bz=1
    field_instance_size=$((((1 + 1) * gy * gz) + (gy + 1) * gz + gy * (gz + 1)))
    isect_log=$(run_benchmark isect -gx "$gx" -gy "$gy" -gz "$gz" -p "$p" -buffer 100)
    noisect_log=$(run_benchmark noisect -gx "$gx" -gy "$gy" -gz "$gz" -p "$p" -buffer 100)
    gpu_us=$(extract_result_value gpu_us "$noisect_log")
    cpu_us=$(extract_result_value cpu_us "$isect_log")
    gpu_isect_us=$(extract_result_value gpu_us "$isect_log")
    cpu_noisect_us=$(extract_result_value cpu_us "$noisect_log")
    num_cells=$(extract_result_value num_cells "$isect_log")
    num_faces=$(extract_result_value num_faces "$isect_log")
    row_file="$task_dir/${app}_p${p}_rep${rep}.csv"
    printf 'app,p,rep,ll_gpu,ll_util,dp_workers,gx,gy,gz,bx,by,bz,num_cells,num_faces,field_instance_size,gpu_us,cpu_us,gpu_noisect_us,cpu_isect_us,gpu_isect_us,cpu_noisect_us,speedup\n' > "$row_file"
    printf '%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s\n' \
      "$app" "$p" "$rep" "$p" "$p" "$p" "$gx" "$gy" "$gz" "$bx" "$by" "$bz" "$num_cells" "$num_faces" "$field_instance_size" \
      "$gpu_us" "$cpu_us" "$gpu_us" "$cpu_us" "$gpu_isect_us" "$cpu_noisect_us" "$(speedup "$cpu_us" "$gpu_us")" >> "$row_file"
    ;;
esac

echo "DONE app=$app p=$p rep=$rep out=$row_file"
