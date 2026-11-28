"""Screen empty row intervals in the selected DEF, keeping all old cells."""
import bisect
from collections import defaultdict
import hashlib
import json
from pathlib import Path
import re

def screen(DEF, sources, expected_instances):
    masters = {}
    for path in sources:
        for match in re.finditer(r'^MACRO (\S+)\s*\n(.*?)^END\s+\1\s*$', path.read_text(), re.M | re.S):
            size = re.search(r'SIZE ([\d.]+) BY ([\d.]+)', match[2])
            if size:
                origin=re.search(r'ORIGIN ([\d.-]+) ([\d.-]+)',match[2])
                # LEF omitting ORIGIN uses the default (0, 0).
                assert origin is None or all(float(v)==0 for v in origin.groups()), ('LEF origin',match[1])
                masters[match[1]] = tuple(round(float(x)*1000) for x in size.groups())
    rows, insts = [], []
    in_components = False
    with DEF.open() as stream:
        for line in stream:
            if line.startswith('UNITS DISTANCE MICRONS'):
                assert line.split()[3] == '1000'
            row = re.match(r'^ROW (\S+) unithd (\d+) (\d+) (\w+) DO (\d+) BY 1 STEP (\d+) 0', line)
            if row:
                n,x,y,o,c,step = row.groups()
                assert int(step) == 460
                rows.append((int(y),int(x),int(x)+int(c)*int(step),n,o))
            if line.startswith('COMPONENTS '):
                expected = int(line.split()[1]); in_components = True
            elif line.startswith('END COMPONENTS'):
                break
            elif in_components and line.lstrip().startswith('- '):
                parts = line.split(); name, master = parts[1:3]
                current = [name, master, line]
                if ';' in line:
                    insts.append(current)
            elif in_components and 'current' in locals():
                current[2] += line
                if ';' in line:
                    insts.append(current)
    assert len(insts) == expected == expected_instances, (len(insts), expected)
    ys = sorted({r[0] for r in rows})
    occupied = defaultdict(list)
    for name, master, body in insts:
        pos = re.search(r'\+ (?:PLACED|FIXED|COVER) \( (\d+) (\d+) \) (\w+)', body)
        assert pos and master in masters, (name, master)
        x,y = map(int, pos.groups()[:2]); orient = pos[3]
        assert orient in ('N','FS','FN','S'), (name, orient)
        w,h = masters[master]
        for ry in ys[bisect.bisect_right(ys,y-2720):bisect.bisect_left(ys,y+h)]:
            occupied[ry].append((x,x+w))
    for spans in occupied.values():
        spans.sort()
    free = []
    for y,x0,x1,n,o in rows:
        cursor = x0
        for a,b in occupied[y]:
            if b <= cursor or a >= x1:
                continue
            if a > cursor:
                free.append((y,cursor,min(a,x1),n,o))
            cursor = max(cursor,b)
            if cursor >= x1:
                break
        if cursor < x1:
            free.append((y,cursor,x1,n,o))
    row_origins={n:x0 for y,x0,x1,n,o in rows}
    result = {'scope': 'DEF/LEF rectangular occupancy screening; no OpenDB reload or placement',
              'instances': len(insts), 'rows': len(rows), 'free_intervals': len(free),
              'total_free_width_um': sum(b-a for y,a,b,n,o in free)/1000,
              'max_free_width_um': max((b-a for y,a,b,n,o in free), default=0)/1000,
              'buf_1_width_um': masters['sky130_fd_sc_hd__buf_1'][0]/1000,
              'intervals_fitting_buf_1_width': sum(a+((-a+row_origins[n])%460)+masters['sky130_fd_sc_hd__buf_1'][0] <= b for y,a,b,n,o in free),
              'sources': {}, 'free_interval_sample': free[:20]}
    for path in [DEF, *sources]:
        digest = hashlib.sha256()
        with path.open('rb') as stream:
            for block in iter(lambda: stream.read(1024*1024), b''):
                digest.update(block)
        result['sources'][str(path)] = digest.hexdigest()
    return result
