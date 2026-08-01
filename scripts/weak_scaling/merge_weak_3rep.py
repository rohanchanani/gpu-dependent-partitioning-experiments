#!/usr/bin/env python3
import csv, statistics, sys, json, time
from pathlib import Path

if len(sys.argv) != 2:
    raise SystemExit('usage: merge_weak_3rep.py OUT_DIR')
out = Path(sys.argv[1])
task_dir = out / 'tasks'
rows = []
all_fields = []
for path in sorted(task_dir.glob('*.csv')):
    with path.open(newline='') as f:
        reader = csv.DictReader(f)
        for r in reader:
            r['source_file'] = str(path)
            rows.append(r)
            for k in r:
                if k not in all_fields:
                    all_fields.append(k)
if not rows:
    raise SystemExit('no task rows found in ' + str(task_dir))
(out / 'weak_scaling_raw.csv').parent.mkdir(parents=True, exist_ok=True)
with (out / 'weak_scaling_raw.csv').open('w', newline='') as f:
    w = csv.DictWriter(f, fieldnames=all_fields)
    w.writeheader(); w.writerows(rows)
summary = []
for app in sorted({r['app'] for r in rows}):
    for p in sorted({int(r['p']) for r in rows if r['app'] == app}):
        group = [r for r in rows if r['app'] == app and int(r['p']) == p]
        if len(group) != 3:
            raise SystemExit(f'expected 3 rows for {app} p={p}, got {len(group)}')
        def vals(k): return [float(r[k]) for r in group]
        gpu = vals('gpu_us'); cpu = vals('cpu_us'); speed = vals('speedup')
        summary.append({
            'app': app, 'p': p, 'n': len(group),
            'gpu_us_median': statistics.median(gpu), 'gpu_us_min': min(gpu), 'gpu_us_max': max(gpu),
            'cpu_us_median': statistics.median(cpu), 'cpu_us_min': min(cpu), 'cpu_us_max': max(cpu),
            'speedup_median': statistics.median(speed), 'speedup_min': min(speed), 'speedup_max': max(speed),
        })
fields = ['app','p','n','gpu_us_median','gpu_us_min','gpu_us_max','cpu_us_median','cpu_us_min','cpu_us_max','speedup_median','speedup_min','speedup_max']
with (out / 'weak_scaling_all_apps_median_summary.csv').open('w', newline='') as f:
    w = csv.DictWriter(f, fieldnames=fields)
    w.writeheader(); w.writerows(summary)
for app in sorted({r['app'] for r in summary}):
    app_rows = [r for r in summary if r['app'] == app]
    with (out / f'weak_scaling_{app}_median_summary.csv').open('w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader(); w.writerows(app_rows)
manifest = {'created_at': time.strftime('%Y-%m-%dT%H:%M:%S%z'), 'out_dir': str(out), 'raw_rows': len(rows), 'summary_rows': len(summary), 'methodology': 'median/min/max of 3 independent executions per app,p point'}
(out / 'manifest.json').write_text(json.dumps(manifest, indent=2, sort_keys=True) + '\n')
print(json.dumps(manifest, indent=2, sort_keys=True))
