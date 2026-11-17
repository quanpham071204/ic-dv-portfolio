#!/usr/bin/env python3
"""Reclassify T042-d and audit immutable sources before any T043 mutation."""
import csv
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import shutil

from analyze_t042 import classify, tables, wire_lengths

ROOT = Path(__file__).resolve().parents[3]
SOC = ROOT / 'SoC'
RUN = SOC / 'openlane/soc/runs/soc-25mhz-T042-d'
OLD = SOC / 'reports/m6-l2/soc-T042/attempt-d'
OUT = SOC / 'reports/m6-l2/soc-T043/baseline'


def sha(p):
    h = hashlib.sha256()
    with p.open('rb') as f:
        for b in iter(lambda: f.read(1048576), b''):
            h.update(b)
    return h.hexdigest()


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    assert (OLD / 'exit.txt').read_text().strip() == '2'
    start = datetime.fromisoformat((OLD / 'started.txt').read_text().strip()).timestamp()
    finish = datetime.fromisoformat((OLD / 'finished.txt').read_text().strip()).timestamp()
    manifest, verified = {}, []
    def record(p):
        assert p.is_file() and p.stat().st_size > 0, p
        manifest[str(p.relative_to(ROOT))] = {'sha256': sha(p), 'bytes': p.stat().st_size}
    for rel, expected in json.loads((OLD / 'raw-report-sha256.json').read_text()).items():
        p = SOC / rel.split('/work/', 1)[1] if '/work/' in rel else RUN / rel
        assert sha(p) == expected, rel
    selected = json.loads((SOC / 'reports/m6-l2/soc-T042/selected.json').read_text())
    assert selected['selected_attempt'] == 'd'
    assert sha(OLD / 'summary.json') == selected['selected_summary_sha256']
    assert sha(SOC / 'openlane/soc/config-T042-d.json') == selected['selected_config_sha256']
    for key, expected in selected['final_gds_sha256'].items():
        assert sha(SOC / key.split('/work/', 1)[1]) == expected
    for p in (OLD / 'raw-report-sha256.json', OLD / 'analysis-provenance.json', OLD / 'selected.json'):
        if p.exists(): record(p)
    for p, expected in json.loads((OLD / 'analysis-provenance.json').read_text())['source_sha256'].items():
        p = Path(p)
        assert sha(p) == expected, p
        record(p)
    for rel, marker in [
        ('59-klayout-drc/klayout-drc.log', 'Total elapsed'),
        ('63-netgen-lvs/netgen-lvs.log', 'LVS Done'),
        ('63-netgen-lvs/reports/lvs.netgen.rpt', 'Circuits match uniquely'),
        ('42-soc-repairantennaspostdrt/soc-repairantennaspostdrt.log', 'T040 repair complete: 0'),
        ('53-openroad-stapostpnr/summary.rpt', 'nom_tt_025C_1v80')]:
        p = RUN / rel
        assert marker in p.read_text(), (p, marker)
        assert start < p.stat().st_mtime <= finish, p
        record(p); verified.append({'source': str(p.relative_to(ROOT)), 'marker': marker})
    for when in ('before', 'after'):
        assert (OLD / f'dmesg-{when}-exit.txt').read_text().strip() == '0'
        record(OLD / f'dmesg-{when}.txt')
    before = (OLD / 'dmesg-before.txt').read_text().splitlines()
    after = (OLD / 'dmesg-after.txt').read_text().splitlines()
    assert after[:len(before)] == before
    assert not any('out of memory' in s.lower() or 'killed process' in s.lower() for s in after[len(before):])
    si = json.loads((RUN / '53-openroad-stapostpnr/state_in.json').read_text())
    so = json.loads((RUN / '53-openroad-stapostpnr/state_out.json').read_text())
    for key in ('odb', 'nl', 'sdc'):
        record(SOC / si[key].removeprefix('/work/'))
    for p in si['spef'].values(): record(SOC / p.removeprefix('/work/'))
    odb42 = RUN / '42-soc-repairantennaspostdrt/soc_top.odb'
    assert sha(odb42) == '0ff64527cc1277c48c93b142cb137458aac6a4ccd8a25c574ec8719850e64cd4'
    record(odb42)
    for p in RUN.glob('5*-*streamout/*.gds'): record(p)
    for p in (RUN / 'resolved.json', SOC / 'openlane/soc/config-T042-d.json', SOC / 'reports/m6-l2/soc-T042/selected.json'):
        record(p)
    assert json.loads((RUN / 'resolved.json').read_text()) == json.loads((OLD / 'resolved.json').read_text())
    shutil.copyfile(RUN / 'resolved.json', OUT / 'resolved.json')
    (OUT / 'metrics.json').write_text(json.dumps(so['metrics'], indent=2)+'\n')
    for p in (RUN / '53-openroad-stapostpnr').glob('*/checks.rpt'):
        dest = OUT / 'sta' / p.parent.name / p.name
        dest.parent.mkdir(parents=True, exist_ok=True)
        assert sha(p) == sha(OLD / 'sta' / p.parent.name / p.name)
        record(p); shutil.copyfile(p, dest)
    snapshot = json.loads((OLD / 'connectivity.json').read_text())
    classify(OUT, snapshot, wire_lengths(RUN / '48-odb-reportwirelength/wire_lengths.csv'), OUT)
    rows = list(csv.DictReader((OUT / 'violations.csv').open()))
    for r in rows:
        r['driver'] = '|'.join(t['pin'] for t in snapshot['nets'][r['net']]['drivers'])
        r['source_odb_sha256'] = snapshot['source_odb_sha256']
        r['source_report'] = str((RUN / '53-openroad-stapostpnr' / r['corner'] / 'checks.rpt').relative_to(ROOT))
    summary = json.loads((OUT / 'classification.json').read_text())
    for corner in summary['corners']:
        for kind in ('slew', 'cap'):
            selected_rows = [r for r in rows if r['corner'] == corner['corner'] and r['check'] == kind and r['exempt'] == 'False']
            corner[kind]['outside_max_actual'] = max((float(r['actual']) for r in selected_rows), default=0)
            corner[kind]['outside_max_ratio'] = max((float(r['ratio']) for r in selected_rows), default=0)
            corner[kind]['outside_groups'] = {field: {key: {'pins': len(values), 'nets': len({r['net'] for r in values})}
                for key in sorted({r[field] for r in selected_rows})
                if (values := [r for r in selected_rows if r[field] == key])}
                for field in ('pin_class', 'net_group', 'severity', 'diode_on_net')}
    for kind in ('slew', 'cap'):
        subset = [r for r in rows if r['check'] == kind and r['exempt'] == 'False']
        summary['aggregate'][kind]['outside_union_pins'] = sorted({r['pin'] for r in subset})
        summary['aggregate'][kind]['outside_union_nets'] = sorted({r['net'] for r in subset})
    (OUT / 'classification.json').write_text(json.dumps(summary, indent=2) + '\n')
    with (OUT / 'violations.csv').open('w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
    # No length filter: the same original target set is retained after buffering.
    targets = {kind: sorted({r['net'] for r in rows if r['check']==kind and r['exempt']=='False'}) for kind in ('slew','cap')}
    data = sorted({n for names in targets.values() for n in names if snapshot['nets'][n]['signal_type']!='CLOCK'
                   and not any(t['cell'].startswith('sky130_sram_') for t in snapshot['nets'][n]['drivers'])
                   and not any(t['pin'].endswith(('/clk0','/clk1','/CLK')) for t in snapshot['nets'][n]['loads'])})
    (OUT / 'target-nets.json').write_text(json.dumps({'definition':'Union of all nine d corners; no post-repair length filter', 'checks':targets, 'probe1_data_nets':data}, indent=2)+'\n')
    (OUT / 'probe1-nets.tcl').write_text('set t043_target_names {\n'+''.join('    {'+n+'}\n' for n in data)+'}\n')
    pins = sorted({r['pin'] for r in rows})
    (OUT / 'trace-pins.json').write_text(json.dumps(pins, indent=2)+'\n')
    (OUT / 'completion-audit.json').write_text(json.dumps({'audited_utc':datetime.now(timezone.utc).isoformat(), 'flow_exit':2, 'deferred_errors':(OLD/'deferred-errors.txt').read_text(), 'markers':verified, 'new_kernel_oom':False, 'sta_state_in':si, 'source_manifest':manifest}, indent=2)+'\n')
    print('Fixed targets', {k:len(v) for k,v in targets.items()}, 'probe1 data nets',len(data))


if __name__ == '__main__': main()
