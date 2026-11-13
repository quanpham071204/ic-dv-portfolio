#!/usr/bin/env python3
"""Print comparable post-route results from collected summaries (SoC cwd)."""
import json
from pathlib import Path
runs = [json.loads(p.read_text()) for p in sorted(Path('reports/m6').glob('run-*/summary.json'))]
print('# M6 post-route comparison\n\nRegenerate: `python3 openlane/compare_reports.py > reports/m6/comparison.md`\n')
def header():
    print('| Metric / corner | ' + ' | '.join(r['run'] for r in runs) + ' |')
    print('|---|' + '---:|' * len(runs))
def row(name, values):
    print('| ' + name + ' | ' + ' | '.join(str(v) for v in values) + ' |')
header()
for key in ('command_exit_code', 'final_directory_present', 'clock_period_ns', 'signoff_metrics_clean', 'sta_fmax_estimate_mhz', 'cell_area_um2', 'core_area_um2', 'die_area_um2', 'cell_count_metric'):
    row(key, [r[key] for r in runs])
for key in runs[0]['violations']:
    row(key, [r['violations'][key] for r in runs])
print('\nSTA estimate is not a frequency sweep. Run-01 exit 127 is an inherited wrapper status; its container status is unknown.\n')
for metric in ('timing__setup__ws', 'timing__hold__ws', 'timing__setup_vio__count', 'design__max_slew_violation__count', 'design__max_cap_violation__count'):
    print('\n## ' + metric + (' (ns)' if metric.endswith('__ws') else '') + '\n')
    header()
    for corner in runs[0]['corners']:
        name = corner['corner']
        row(name, [next(c[metric] for c in r['corners'] if c['corner'] == name) for r in runs])
