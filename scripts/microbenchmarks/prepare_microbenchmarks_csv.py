#!/usr/bin/env python3
from pathlib import Path
import csv


root = Path(__file__).resolve().parents[2]
src = root / 'data/raw/microbenchmarks/tile_sweep_publication_summary_log_axis.csv'
dst = root / 'data/final/microbenchmarks.csv'

columns = [
    'run_id','collection','op','op_label','dimension','dimension_label','density',
    'sparse_factor','backend','timing_source','buffer_percent','num_repetitions',
    'median_us','median_ms','min_us','max_us','speedup_cpu_over_gpu','d1','d2',
    'num_nodes','num_edges','num_spaces','num_pieces','gpu_tiles_median',
    'gpu_tiles_min','gpu_tiles_max','gpu_oom_backoffs_median','gpu_oom_backoffs_min',
    'gpu_oom_backoffs_max','gpu_host_fallback_median','gpu_host_fallback_min',
    'gpu_host_fallback_max','gpu_input_rects_median','gpu_input_rects_min',
    'gpu_input_rects_max','gpu_scratch_bytes_median','gpu_scratch_bytes_min',
    'gpu_scratch_bytes_max','field_mode','block_volume','source_dataset','notes'
]

dim_labels = {'1d': '1D -> 1D', '2d': '2D -> 2D', '3d': '3D -> 3D'}
op_labels = {'image': 'Image', 'preimage': 'Preimage'}
backend = {'cpu_source': 'CPU', 'gpu_source': 'GPU'}
timing = {'cpu_source': 'cpu_us', 'gpu_source': 'gpu_us'}

source_dataset = '/pscratch/sd/r/rchanani/realm/.local/tile_sweep_publication_block_random_interactive_56233373_20260720_162228/tile_sweep_publication_summary_log_axis.csv'
notes = ('Block-random full-dimensional ImageTest/PreimageTest coordinate generation; '
         'log-axis buffer sweep; dense -f 1, sparse -f 5; problem sizes use 1M field elements in every dimension: '
         '1d n=e=1000000, 2d n=e=1000 (1000x1000), 3d n=e=100 (100x100x100); '
         'block-random point fields use block_volume=1024; 3 independent repetitions per point; '
         'medians reported with min/max; GPU source uses -dp:noisectopt; CPU source uses default intersection optimization; '
         'each shard ran on one exclusive Perlmutter GPU node with one GPU visible.')

with src.open(newline='') as f:
    rows = list(csv.DictReader(f))

out_rows = []
for r in rows:
    ts = r['timing_source']
    out = {c: '' for c in columns}
    out.update({
        'run_id': 'block_random_3rep_56233373',
        'collection': 'block_random_image_preimage_log_axis',
        'op': r['op'],
        'op_label': op_labels.get(r['op'], r['op'].title()),
        'dimension': r['dimension'],
        'dimension_label': dim_labels.get(r['dimension'], r['dimension']),
        'density': r['density'],
        'sparse_factor': r['sparse_factor'],
        'backend': backend.get(ts, ts),
        'timing_source': timing.get(ts, ts),
        'buffer_percent': r['buffer_size'],
        'num_repetitions': r['n'],
        'median_us': r['median_us'],
        'median_ms': r['median_ms'],
        'min_us': r['min_us'],
        'max_us': r['max_us'],
        'speedup_cpu_over_gpu': r.get('speedup_cpu_over_gpu', ''),
        'd1': r['d1'],
        'd2': r['d2'],
        'num_nodes': r['num_nodes'],
        'num_edges': r['num_edges'],
        'num_spaces': r['num_spaces'],
        'num_pieces': r['num_pieces'],
        'field_mode': 'block_random',
        'block_volume': '1024',
        'source_dataset': source_dataset,
        'notes': notes,
    })
    for k in [
        'gpu_tiles_median','gpu_tiles_min','gpu_tiles_max',
        'gpu_oom_backoffs_median','gpu_oom_backoffs_min','gpu_oom_backoffs_max',
        'gpu_host_fallback_median','gpu_host_fallback_min','gpu_host_fallback_max',
        'gpu_input_rects_median','gpu_input_rects_min','gpu_input_rects_max',
        'gpu_scratch_bytes_median','gpu_scratch_bytes_min','gpu_scratch_bytes_max'
    ]:
        out[k] = r.get(k, '')
    out_rows.append(out)

with dst.open('w', newline='') as f:
    writer = csv.DictWriter(f, fieldnames=columns)
    writer.writeheader()
    writer.writerows(out_rows)

print(dst)
print('rows', len(out_rows))
