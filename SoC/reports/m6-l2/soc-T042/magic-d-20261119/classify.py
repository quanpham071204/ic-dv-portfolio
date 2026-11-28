import bisect
import collections
import datetime
import json
import pathlib
import re

out = pathlib.Path(__file__).resolve().parent
assert json.loads((out / 'magic-exit.json').read_text())['exit_code'] == 0
log = (out / 'magic.log').read_text()
assert 'DRC Checking DONE' in log and 'T042_MAGIC_ERROR' not in log
meta = json.loads((out / 'macro-outlines.json').read_text())
macros = meta['macros']
assert len(macros) == 16
xs = sorted({m['bbox_um'][0] for m in macros})
ys = sorted({m['bbox_um'][1] for m in macros})
grid = {(m['bbox_um'][0], m['bbox_um'][1]): m for m in macros}
assert len(grid) == 16

rules = collections.defaultdict(
    lambda: dict(
        total=0,
        inside=0,
        outside=0,
        crossing=0,
        inside_by_center=0,
        outside_by_center=0,
    )
)
per_macro = collections.Counter()
per_macro_center = collections.Counter()
total = inside = outside = crossing = inside_center = outside_center = 0
rule = None
declared = None
samples = 0
start = datetime.datetime.now(datetime.timezone.utc).isoformat()
report = out / 'reports/drc_violations.magic.rpt'

with report.open() as f, (out / 'outside-boxes-sample.jsonl').open('w') as sample:
    for line in f:
        s = line.strip()
        if not s or s == 'soc_top' or s.startswith('----'):
            continue
        if s.startswith('[INFO] COUNT:'):
            declared = int(s.split(':', 1)[1])
            continue
        if s.startswith('[INFO]'):
            continue
        if not line[0].isspace():
            rule = s
            continue
        assert rule and s.endswith('um'), s
        coords = [float(v[:-2]) for v in s.split()]
        assert len(coords) == 4
        x1, y1, x2, y2 = coords
        assert x1 <= x2 and y1 <= y2
        total += 1
        entry = rules[rule]
        entry['total'] += 1

        ix, iy = bisect.bisect_right(xs, x1) - 1, bisect.bisect_right(ys, y1) - 1
        m = grid.get((xs[ix], ys[iy])) if ix >= 0 and iy >= 0 else None
        if m and x2 <= m['bbox_um'][2] and y2 <= m['bbox_um'][3]:
            inside += 1
            entry['inside'] += 1
            per_macro[m['instance']] += 1
        else:
            outside += 1
            entry['outside'] += 1
            cross = any(
                x1 < b[2] and x2 > b[0] and y1 < b[3] and y2 > b[1]
                for b in (m['bbox_um'] for m in macros)
            )
            if cross:
                crossing += 1
                entry['crossing'] += 1
            if samples < 1000:
                sample.write(
                    json.dumps(
                        {
                            'rule': rule,
                            'bbox_um': coords,
                            'crosses_macro_boundary': cross,
                        }
                    )
                    + '\n'
                )
                samples += 1

        cx, cy = 0.5 * (x1 + x2), 0.5 * (y1 + y2)
        cix, ciy = bisect.bisect_right(xs, cx) - 1, bisect.bisect_right(ys, cy) - 1
        cm = grid.get((xs[cix], ys[ciy])) if cix >= 0 and ciy >= 0 else None
        if cm and cx <= cm['bbox_um'][2] and cy <= cm['bbox_um'][3]:
            inside_center += 1
            entry['inside_by_center'] += 1
            per_macro_center[cm['instance']] += 1
        else:
            outside_center += 1
            entry['outside_by_center'] += 1

assert declared is not None and total == declared, (total, declared)
assert total == inside + outside
assert total == inside_center + outside_center
printed = re.search(r'\[INFO\] COUNT: (\d+)', log)
assert printed and int(printed.group(1)) == total

res = {
    'started_utc': start,
    'finished_utc': datetime.datetime.now(datetime.timezone.utc).isoformat(),
    'unit': 'error boxes, not distinct physical faults',
    'classification': meta['classification'],
    'total': total,
    'inside': inside,
    'outside_including_crossing': outside,
    'crossing': crossing,
    'inside_by_center': inside_center,
    'outside_by_center': outside_center,
    'rules': dict(rules),
    'inside_per_macro': dict(per_macro),
    'inside_per_macro_by_center': dict(per_macro_center),
    'outside_samples': samples,
    'report_mtime_utc': datetime.datetime.fromtimestamp(
        report.stat().st_mtime, datetime.timezone.utc
    ).isoformat(),
}
(out / 'classification.json').write_text(json.dumps(res, indent=2) + '\n')
print(
    json.dumps(
        {
            k: v
            for k, v in res.items()
            if k not in ('rules', 'inside_per_macro', 'inside_per_macro_by_center')
        }
    )
)
