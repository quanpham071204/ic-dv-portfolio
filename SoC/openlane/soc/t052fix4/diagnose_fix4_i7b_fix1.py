#!/usr/bin/env python3
"""Audit every registered anchor using SHA-bound B600 ODB audit/DEF/LEF evidence."""
from __future__ import annotations

import argparse
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
from fix4_i7b_common import HOME, I6, norm, read, write, sha, require
from fix4_i5b_common import output_seal
from measure_t052 import def_components_and_nets
from insert_t052 import COMPLETE_MARKER

ATTEMPT1_SHA = '6103d9b8fd56b7f5fe0a2836f9bd88359e4974377a119080a71b6e49b0f49a91'
ATTEMPT1_HEAD = '38f9092fa9f5304420df67780b8883c1c000dc20'
REPO = HERE.parents[3]


def lef_models(paths):
    models = {}
    for path in paths:
        macro = pin = None
        for lineno, line in enumerate(path.read_text().splitlines(), 1):
            fields = line.split()
            if not fields:
                continue
            if fields[0] == 'MACRO':
                macro = fields[1]
                require(macro not in models, 'Duplicate LEF macro ' + macro)
                models[macro] = {'class': None, 'pins': {}, 'path': str(path), 'line': lineno}
            elif macro and fields[0] == 'CLASS':
                models[macro]['class'] = fields[1:-1]
            elif macro and fields[0] == 'PIN':
                pin = fields[1]
                models[macro]['pins'][pin] = {'direction': None, 'gate_area': [], 'line': lineno}
            elif macro and pin and fields[0] == 'DIRECTION':
                models[macro]['pins'][pin]['direction'] = fields[1]
            elif macro and pin and fields[0] == 'ANTENNAGATEAREA':
                models[macro]['pins'][pin]['gate_area'].append(float(fields[1]))
            elif fields[:2] == ['END', pin]:
                pin = None
            elif fields[:2] == ['END', macro]:
                macro = None
    return models


def diagnose(output):
    pre = REPO / 'AI/T052-fix4-I7B-registration/pre_spec.json'
    require(sha(pre) == ATTEMPT1_SHA == pre.with_suffix('.sha256').read_text().split()[0],
            'Attempt 1 registration changed')
    doc = read(pre)
    registered = {r['host']: r['sha256'] for r in doc['files'] + doc['host_only_files']}
    checked = {}
    def bound(path):
        path = Path(path)
        require(sha(path) == registered[str(path)], 'Registered evidence changed: ' + str(path))
        checked[str(path)] = sha(path)
        return path
    source = doc['sources']['B600-ARE']
    odb_path = bound(source['host_views']['odb'])
    def_path = bound(source['host_views']['def'])
    audit_path = bound(source['host_audit'])
    audit = read(audit_path)
    require(audit['complete'] == COMPLETE_MARKER and
            audit['source_hashes']['/out/40-soc-insertchannelwaypoints/soc_top.odb'] == sha(odb_path),
            'Audit does not describe registered B600 ODB')
    # Verify the enclosing B600 output seal, including the audit and all design views.
    root = audit_path.parents[2]
    output_seal(root, read(root / 'output-seal.json')['parent_pre_spec_sha256'])
    output_seal(I6 / 'outputs/B600', sha(I6 / 'registration/pre_spec.json'))
    measurement = read(bound(I6 / 'outputs/B600/measurement.json'))
    bound(I6 / 'outputs/B600/report-sections.json')
    bound(I6 / 'outputs/B600/antenna-all.rpt')
    config = read(HOME / 't052-fix4-I7B-scratch/outputs/B600-ARE/mutation/mutation.request.json')['config']
    lef_names = list(config['CELL_LEFS'])
    for macro in config['MACROS'].values():
        lef_names.extend(macro['lef'])
    # GPIO/core-side alternate LEFs are registered but are not loaded by this design.
    lefs = [bound(HOME / 'm6-pdk' / p.removeprefix('/pdk/')) for p in lef_names]
    models = lef_models(lefs)
    components, nets, terminals = def_components_and_nets(def_path)
    audit_terms = {norm(p): norm(n) if n else None for p, n in audit['terminal_nets'].items()}
    # DEF NETS are ordinary nets; + USE is the serialized dbSigType (default SIGNAL).
    section = re.search(r'(?ms)^NETS\s+\d+\s*;(.*?)^END NETS\s*$', def_path.read_text())[1]
    net_types = {}
    for statement in section.split(';'):
        match = re.match(r'\s*-\s+(\S+)', statement)
        if match:
            use = re.search(r'\+\s+USE\s+(\S+)', statement)
            net_types[norm(match[1])] = use[1] if use else 'SIGNAL'
    rows = []
    event_id = 1
    for net, pins in doc['plan']['gate_anchors'].items():
        for anchor in pins:
            inst, pin = anchor.rsplit('/', 1)
            master = components.get(inst)
            model = models.get(master, {})
            term = model.get('pins', {}).get(pin, {})
            checks = {'exists': anchor in audit_terms and anchor in terminals,
                'same_net': audit_terms.get(anchor) == terminals.get(anchor) == net,
                'input': term.get('direction') == 'INPUT',
                'non_clock': pin not in ('CLK', 'clk0', 'clk1'),
                'non_block': bool(model.get('class')) and model['class'][0] != 'BLOCK',
                'data_signal': net in nets and net_types.get(net) == 'SIGNAL',
                'master_agrees': master == audit['instances'].get(inst, [None])[0]}
            rows.append({'net': net, 'anchor': anchor, 'first_event': event_id,
                'master': master, 'lef_class': model.get('class'), 'direction': term.get('direction'),
                'gate_area_um2': term.get('gate_area'), 'lef': model.get('path'),
                'lef_pin_line': term.get('line'), 'checks': checks,
                'valid': all(checks.values()), 'failed': [k for k, v in checks.items() if not v],
                'raw_SWIG_proxy_comparison': 'identity comparison, fails even for equal underlying net names'})
            event_id += 4
    require(len(rows) == 49 and event_id == 197, 'Anchor inventory drift')
    missing = measurement['missing_nets']
    macro_inputs = {n: [] for n in missing}
    for anchor, net in audit_terms.items():
        if net not in macro_inputs or '/' not in anchor:
            continue
        inst, pin = anchor.rsplit('/', 1)
        master = audit['instances'][inst][0]
        model = models[master]
        term = model['pins'][pin]
        if model['class'][0] == 'BLOCK' and term['direction'] == 'INPUT':
            macro_inputs[net].append({'anchor': anchor, 'master': master,
                'gate_area_um2': term['gate_area'], 'lef': model['path'], 'line': term['line']})
    sram = {n: pins for n, pins in macro_inputs.items() if pins}
    require(len(missing) == 128 and len(sram) == 125 and
            all('sram' in p['master'] and not p['gate_area_um2'] for pins in sram.values() for p in pins),
            'Independent SRAM diagnosis disagrees')
    result = {'schema': 'I7B-FIX1-anchor-diagnosis-v1', 'EDA_executed': False,
        'method': 'sealed B600 ODB audit, matching DEF and original PDK LEF; no live OpenDB binding',
        'attempt_1_pre_spec_sha256': ATTEMPT1_SHA, 'attempt_1_status': 'FAIL at mutation; unchanged',
        'source_odb_sha256': sha(odb_path), 'source_audit_sha256': sha(audit_path),
        'source_output_seal_verified': True, 'I6B_output_seal_verified': True,
        'anchor_count': len(rows), 'valid_count': sum(r['valid'] for r in rows),
        'invalid': [r for r in rows if not r['valid']], 'anchors': rows,
        'first_rejected_event': {'instance': 'T052_ARE_diode_1', 'net': rows[0]['net'],
            'anchor': rows[0]['anchor'], 'failed_expression': 'sink.getNet() == net',
            'basis': 'all other predicates pass sealed evidence; insert_t052.same_net documents SWIG identity',
            'runtime_proxy_probe': None},
        'I7A_independent_confirmation': {'missing': len(missing), 'SRAM_missing_gate_area': len(sram),
            'nets': sram, 'other_three': sorted(set(missing) - set(sram)),
            'R4_prime': 'null/FAIL remains mandatory, even if all 39 repaired nets become clean'},
        'sources_sha256': checked}
    write(output / 'diagnosis.json', result)
    lines = ['event\tnet\tanchor\tmaster\tdirection\tclass\texists\tsame_net\tnon_clock\tnon_block\tvalid']
    for row in rows:
        checks = row['checks']
        lines.append('\t'.join(map(str, [row['first_event'], row['net'], row['anchor'], row['master'],
            row['direction'], ' '.join(row['lef_class']), checks['exists'], checks['same_net'],
            checks['non_clock'], checks['non_block'], row['valid']])))
    (output / 'anchors.tsv').write_text('\n'.join(lines) + '\n')
    print(f'49 anchors: {sum(r["valid"] for r in rows)} valid; {len(sram)}/128 missing nets lack SRAM gate area')
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    diagnose(args.output)
