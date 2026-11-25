#!/usr/bin/env python3
"""T052 readers, coverage validators, D5 residual model, and offline checks.

Importing this module performs no EDA or filesystem work. Host collection never
imports OpenROAD/OpenLane or executes tools. Unmeasured quantities remain null
with CHƯA KIỂM / UNKNOWN status and never pass gates by default.
"""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import copy
import csv
from decimal import Decimal
import gzip
import hashlib
import json
import math
import os
from pathlib import Path
import pwd
import re
import tempfile
from unittest.mock import patch

O = 'SoC/openlane/soc'
R = 'SoC/reports/m6-l2/soc-T052'
D = O + '/runs/soc-25mhz-T042-d'
PVT = ['tt_025C_1v80', 'ss_100C_1v60', 'ff_n40C_1v95']
CORNERS = sorted(rc + '_' + p for rc in ['min', 'nom', 'max'] for p in PVT)
SAMPLES = {'QS': 'g_tensor_sram.u_tensor_ram.dout[7][7]', 'QU': '_16400_', 'QC': 'net6044'}
SAMPLE_GROUPS = {'QS': 'macro_output', 'QU': 'data_long', 'QC': 'clock'}
GROUPS = {'data_long': 250, 'data_short': 19, 'macro_output': 51, 'clock': 4}
COMPLETE_MARKERS = ('T052_COMPLETE', 'T051_COMPLETE')
BASELINE_PREFIXES = (
    D + '/',
    'SoC/reports/m6-l2/soc-T044-H1/runtime/',
    'SoC/reports/m6-l2/soc-T045/runtime/',
)

# D1: OpenSTA '*' in get_pins does not cross '/', so match macro pins explicitly.
MACRO_PIN_SELECTOR = '-through [get_pins {*u_macro/*}]'

# D2: Exactly 160 unused SRAM port-1 inputs tied constant in RTL (never port-0).
PORT1_UNUSED_ENDPOINTS = frozenset(
    f'g_{kind}_sram.u_{kind}_ram.g_bank[{bank}].u_macro/{pin}'
    for kind in ['cpu', 'tensor']
    for bank in range(8)
    for pin in [f'addr1[{i}]' for i in range(9)] + ['csb1']
)
PORT0_MACRO_INPUTS = frozenset(
    f'g_{kind}_sram.u_{kind}_ram.g_bank[{bank}].u_macro/{pin}'
    for kind in ['cpu', 'tensor']
    for bank in range(8)
    for pin in ([f'addr0[{i}]' for i in range(9)] +
                [f'din0[{i}]' for i in range(32)] +
                [f'wmask0[{i}]' for i in range(4)] +
                ['csb0', 'web0', 'clk0'])
)

# D3: Exactly 512 unused SRAM port-1 outputs connected only to 1-terminal dummy nets.
DOUT1_UNUSED_DRIVERS = frozenset(
    f'g_{kind}_sram.u_{kind}_ram.g_bank[{bank}].u_macro/dout1[{bit}]'
    for kind in ['cpu', 'tensor']
    for bank in range(8)
    for bit in range(32)
)

ROW = re.compile(r'^(\S+)\s+([\d.eE+-]+)\s+([\d.eE+-]+)\s+([\d.eE+-]+)\s+\((MET|VIOLATED)\)$')
UNCONSTRAINED_HDR = re.compile(r'^Warning:\s+There are (\d+) unconstrained endpoints\.$')
DIAG_HDR = re.compile(r'^(Warning|Error):')


def require(ok, message):
    """Raise ValueError with message when an invariant fails."""
    if not ok:
        raise ValueError(message)


def read(path):
    """Parse strict JSON rejecting duplicate keys and non-finite constants."""
    def unique(pairs):
        out = {}
        for k, v in pairs:
            require(k not in out, 'Duplicate JSON key: ' + k)
            out[k] = v
        return out
    return json.loads(Path(path).read_text(), object_pairs_hook=unique,
                      parse_constant=lambda x: (_ for _ in ()).throw(ValueError(x)))


def sha(path):
    """Compute SHA-256 hex digest of a file using 1 MiB chunks."""
    h = hashlib.sha256()
    with Path(path).open('rb') as f:
        for part in iter(lambda: f.read(1048576), b''):
            h.update(part)
    return h.hexdigest()


def write(path, value):
    """Atomically write strict JSON with UTF-8 encoding."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(path.suffix + '.tmp')
    temp.write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + '\n')
    temp.replace(path)


def norm(s):
    """Strip OpenROAD/DEF backslash escapes."""
    return s.replace('\\', '')


def tcl_quote(s):
    """Quote a literal string safely for OpenSTA/OpenROAD Tcl commands."""
    s = str(s)
    require('{' not in s and '}' not in s and '\n' not in s, 'Unsafe Tcl literal')
    return '{' + s + '}'


def sta_target_groups(bank5_inst='g_cpu_sram.u_cpu_ram.g_bank[5].u_macro'):
    """Return targeted report_checks selectors with D1 macro pin fix."""
    bank5 = '^' + re.escape(bank5_inst) + '$'
    return {
        'bank5_launch': '-from [get_cells -regexp ' + tcl_quote(bank5) + ']',
        'bank5_capture': '-to [get_cells -regexp ' + tcl_quote(bank5) + ']',
        'macro': MACRO_PIN_SELECTOR,
        'resetn': '-from [get_ports resetn]',
    }


def _real_home():
    """Return user's real passwd home directory even when HOME is sandboxed."""
    return Path(pwd.getpwuid(os.getuid()).pw_dir)


def pdk_root():
    """Resolve the pinned Sky130 PDK directory without mutating anything."""
    env = os.environ.get('T052_PDK_ROOT')
    if env:
        return Path(env)
    cand = Path.home() / 'm6-pdk'
    if cand.is_dir():
        return cand
    return _real_home() / 'm6-pdk'


def baseline_root(root):
    """Resolve read-only fallback root containing gitignored T042-d runs."""
    env = os.environ.get('T052_BASELINE_ROOT')
    if env:
        return Path(env).resolve()
    cand = _real_home() / 'soc-teleport'
    if cand.is_dir():
        return cand.resolve()
    return Path(root).resolve()


def resolve(root, name, phase=None):
    """Resolve repo, PDK, and read-only historical baseline paths cleanly."""
    root = Path(root).resolve()
    pdk = pdk_root().resolve()
    b_root = baseline_root(root)
    allow_b_root = False
    if name.startswith('/work/'):
        rel = 'SoC/' + name[6:]
        p = root / rel
        if not p.is_file() and rel.startswith(BASELINE_PREFIXES) and (b_root / rel).is_file():
            p = b_root / rel
            allow_b_root = True
    elif name.startswith('/pdk/'):
        p = pdk / name[5:]
    elif name.startswith('/out/'):
        require(phase in ['dry', 'BASE', 'C600', 'QS', 'QU', 'QC', 'G40'], 'Unbound /out path')
        p = root / O / 'runs' / ('dry-T052' if phase == 'dry' else 'soc-T052-' + phase) / name[5:]
    elif Path(name).is_absolute():
        p = Path(name)
        if not p.is_file() and str(p).startswith(str(_real_home() / 'm6-pdk')):
            suffix = Path(name).relative_to(_real_home() / 'm6-pdk')
            p = pdk / suffix
        elif p.resolve().is_relative_to(b_root):
            rel = str(p.resolve().relative_to(b_root))
            if rel.startswith(BASELINE_PREFIXES) or rel == 'SoC/reports/m6-l2/soc-T042/attempt-d/violations.csv':
                allow_b_root = True
    else:
        p = root / name
        if not p.is_file() and name.startswith(BASELINE_PREFIXES) and (b_root / name).is_file():
            p = b_root / name
            allow_b_root = True
    allowed = [root, pdk] + ([b_root] if allow_b_root else [])
    require(any(p.resolve().is_relative_to(a.resolve()) for a in allowed), 'Input escapes roots: ' + name)
    require(p.is_file(), 'Missing input: ' + str(p))
    return p


def finite(x):
    """Validate and convert a numeric scalar to finite float."""
    require(type(x) in [int, float, Decimal] and math.isfinite(x), 'Missing/nonfinite number')
    return float(x)


def require_single_marker(text, context):
    """Require exactly one T052_COMPLETE or T051_COMPLETE line in a report."""
    lines = text.splitlines()
    count = sum(1 for line in lines if line in COMPLETE_MARKERS)
    require(count == 1, 'Missing/repeated completion marker: ' + str(context))


def checks(path, marker=None):
    """Parse OpenSTA report_check_types -max_slew -max_capacitance output."""
    text = Path(path).read_text()
    if marker == 'ANY_COMPLETE':
        require_single_marker(text, path)
    elif marker:
        require(text.splitlines().count(marker) == 1, 'Missing/repeated completion marker: ' + str(path))
    sections, out, section = Counter(), {}, None
    for line in text.splitlines():
        s = line.strip()
        if s in ['max slew', 'max capacitance']:
            section = 'slew' if s == 'max slew' else 'cap'
            sections[section] += 1
            continue
        if line.startswith(('max fanout', 'H1_P2_', 'T051_', 'T052_')):
            section = None
        match = ROW.fullmatch(s) if section else None
        if match:
            pin, limit, actual, slack_val, status = match.groups()
            limit, actual, slack_val = map(Decimal, [limit, actual, slack_val])
            require(all(x.is_finite() for x in [limit, actual, slack_val]), 'Nonfinite electrical row')
            require(limit > 0 and actual >= 0 and (actual > limit) == (status == 'VIOLATED'), 'Inconsistent check')
            key = (section, norm(pin))
            require(key not in out, 'Repeated electrical pin')
            out[key] = {'limit': limit, 'actual': actual, 'violated': status == 'VIOLATED'}
        elif section and '(VIOLATED)' in line:
            raise ValueError('Unparsed electrical violation: ' + line)
    require(sections == {'slew': 1, 'cap': 1}, 'Missing electrical sections: ' + str(path))
    return out


def violations(reports, exceptions):
    """Return all (corner, check, pin) tuples violated outside the 208 slew exceptions."""
    return {
        (c, kind, pin)
        for c, rows in reports.items()
        for (kind, pin), row in rows.items()
        if row['violated'] and not (kind == 'slew' and pin in exceptions)
    }


def clock_pair(a, b):
    """Compare two clock check dictionaries; unequal/empty sets return UNKNOWN."""
    left, right = set(a), set(b)
    encode = lambda s: [list(x) for x in sorted(s)]
    result = {'reference_check_pins': encode(left), 'measured_check_pins': encode(right)}
    if not left or left != right:
        return {**result, 'status': 'UNKNOWN', 'regression_count': None, 'measurement_status': 'CHƯA KIỂM'}
    return {
        **result,
        'status': 'MEASURED',
        'regression_count': sum(b[k]['actual'] > a[k]['actual'] or b[k]['limit'] != a[k]['limit'] for k in left),
    }


def snapshot(path):
    """Load gzipped d42/locked snapshot and normalize backslash-escaped names."""
    with gzip.open(path, 'rt') as f:
        data = json.load(f)
    for key in ['instances', 'nets']:
        old = data[key]
        data[key] = {norm(k): v for k, v in old.items()}
        require(len(old) == len(data[key]), 'Ambiguous escaped names')
    return data


def descendants(data, root):
    """Walk noninverting buffer descendants of a net to collect functional leaves."""
    todo, seen, leaves = [root], set(), set()
    while todo:
        name = todo.pop()
        if name in seen:
            continue
        seen.add(name)
        for inst, pin in data['nets'][name]['terms']:
            inst = norm(inst)
            cell = data['instances'][inst]
            if cell['pins'][pin]['direction'] != 'INPUT' or '__diode_' in cell['master']:
                continue
            outputs = [norm(v['net']) for v in cell['pins'].values() if v['direction'] == 'OUTPUT' and v['net']]
            if re.search(r'__(?:clkbuf|buf|dlymetal\w*|dlygate\w*)_\d+$', cell['master']) and outputs:
                require(len(outputs) == 1, 'Ambiguous noninverting buffer')
                todo.extend(outputs)
            else:
                leaves.add(inst + '/' + pin)
    return sorted(seen - {root}), sorted(leaves)


def pin_edge(box, outline=None):
    """Compute pin center or unique macro-outline edge intersection in DBU."""
    a, b, c, d = box
    require(a <= c and b <= d, 'Invalid pin bbox')
    if outline is None:
        return [(a + c) / 2, (b + d) / 2]
    x0, y0, x1, y1 = outline
    points = [[x, (max(b, y0) + min(d, y1)) / 2] for x in [x0, x1] if a <= x <= c and max(b, y0) <= min(d, y1)]
    points += [[(max(a, x0) + min(c, x1)) / 2, y] for y in [y0, y1] if b <= y <= d and max(a, x0) <= min(c, x1)]
    require(len(points) == 1, 'No unique pin/outline intersection')
    return points[0]


def locks(data, names):
    """Find dont_touch driver/load pairs across a set of nets."""
    out = []
    for name in names:
        drivers, loads = [], []
        for inst, pin in data['nets'][name]['terms']:
            inst = norm(inst)
            cell = data['instances'][inst]
            if cell['dont_touch']:
                (drivers if cell['pins'][pin]['direction'] == 'OUTPUT' else loads).append(inst + '/' + pin)
        out.extend({'net': name, 'driver': a, 'load': b} for a in drivers for b in loads)
    return out


def walk_paths(value):
    """Yield all /work/ and /pdk/ path strings nested inside JSON structures."""
    if isinstance(value, dict):
        for x in value.values():
            yield from walk_paths(x)
    elif isinstance(value, list):
        for x in value:
            yield from walk_paths(x)
    elif isinstance(value, str) and value.startswith(('/work/', '/pdk/')):
        yield value


def def_net_table(path):
    """Read complete signal connectivity from DEF NETS without EDA bindings."""
    text = Path(path).read_text()
    matches = list(re.finditer(r'^NETS\s+(\d+)\s*;(.*?)^END NETS\s*$', text, re.M | re.S))
    require(len(matches) == 1, 'Missing/ambiguous DEF NETS: ' + str(path))
    section = matches[0]
    nets, terminals = {}, {}
    for statement in section[2].split(';'):
        match = re.match(r'\s*-\s+(\S+)', statement)
        if not match:
            continue
        name = norm(match[1])
        require(name not in nets, 'Repeated DEF net: ' + name)
        pairs = [(norm(i), norm(p)) for i, p in re.findall(r'\(\s*(\S+)\s+(\S+)\s*\)', statement.split('+', 1)[0])]
        require(len(pairs) == len(set(pairs)), 'Repeated DEF endpoint: ' + name)
        nets[name] = pairs
        for inst, pin in pairs:
            if inst == 'PIN':
                continue
            terminal = inst + '/' + pin
            require(terminal not in terminals, 'DEF terminal on multiple nets: ' + terminal)
            terminals[terminal] = name
    require(len(nets) == int(section[1]), 'Incomplete DEF NETS: ' + str(path))
    return nets, terminals


def def_components_and_nets(path):
    """Read DEF COMPONENTS masters alongside DEF NETS connectivity."""
    text = Path(path).read_text()
    comp_matches = list(re.finditer(r'^COMPONENTS\s+(\d+)\s*;(.*?)^END COMPONENTS\s*$', text, re.M | re.S))
    require(len(comp_matches) == 1, 'Missing/ambiguous DEF COMPONENTS: ' + str(path))
    items = re.findall(r'^\s*-\s+(\S+)\s+(\S+)\b', comp_matches[0][2], re.M)
    components = {}
    for inst, master in items:
        key = norm(inst)
        require(key not in components, 'Repeated DEF component: ' + key)
        components[key] = master
    require(len(components) == int(comp_matches[0][1]), 'Incomplete DEF COMPONENTS: ' + str(path))
    nets, terminals = def_net_table(path)
    return components, nets, terminals


def def_conb_nets(components, terminals):
    """Return the set of nets driven by sky130_fd_sc_hd__conb_* constant cells."""
    out = set()
    for inst, master in components.items():
        if master.startswith('sky130_fd_sc_hd__conb_'):
            for pin in ('HI', 'LO'):
                net = terminals.get(inst + '/' + pin)
                if net:
                    out.add(net)
    return out


def check_setup_coverage(coverage_text, def_terminals=None, conb_nets=None):
    """Validate check_setup -verbose output while isolating D2 port-1 SRAM pins.

    Never masks port-0 pins, non-SRAM pins, non-constant port-1 ties, or any
    additional warning/error produced by OpenSTA.
    """
    require_single_marker(coverage_text, 'coverage.rpt')
    body_lines = [line for line in coverage_text.splitlines() if line not in COMPLETE_MARKERS]
    if not any(line.strip() for line in body_lines):
        return {
            'missing_count': 0,
            'unconstrained_pins': [],
            'port1_exempt_count': 0,
            'unexpected_pins': [],
            'other_diagnostics': 0,
        }
    expected_count = None
    in_unconstrained = False
    unconstrained_pins = []
    other_diagnostics = 0
    for line in body_lines:
        stripped = line.strip()
        if not stripped:
            continue
        if DIAG_HDR.match(line):
            m = UNCONSTRAINED_HDR.fullmatch(stripped)
            if m and expected_count is None:
                expected_count = int(m.group(1))
                in_unconstrained = True
            else:
                in_unconstrained = False
                other_diagnostics += 1
            continue
        if line[0].isspace():
            if in_unconstrained:
                unconstrained_pins.append(norm(stripped))
            continue
        raise ValueError('Unrecognized setup coverage report line: ' + line)
    if expected_count is not None:
        require(len(unconstrained_pins) == expected_count and len(unconstrained_pins) == len(set(unconstrained_pins)),
                'Unconstrained endpoint count mismatch')
    unexpected = []
    port1_exempt = 0
    for pin in unconstrained_pins:
        if pin not in PORT1_UNUSED_ENDPOINTS:
            unexpected.append(pin)
        elif def_terminals is not None and conb_nets is not None and def_terminals.get(pin) not in conb_nets:
            unexpected.append(pin)
        else:
            port1_exempt += 1
    return {
        'missing_count': other_diagnostics + len(unexpected),
        'unconstrained_pins': unconstrained_pins,
        'port1_exempt_count': port1_exempt,
        'unexpected_pins': unexpected,
        'other_diagnostics': other_diagnostics,
    }


def _classify_unannotated(pin, master, net_name, net_degree, net_has_port):
    """Return valid annotation exemption reason or None if unexplained."""
    if master.startswith('sky130_fd_sc_hd__conb_'):
        return 'constant-driver'
    if net_name is None:
        return 'unconnected-dummy-output'
    if (pin in DOUT1_UNUSED_DRIVERS and master == 'sky130_sram_2kbyte_1rw1r_32x512_8' and
            net_degree == 1 and not net_has_port):
        return 'unconnected-dummy-output'
    return None


def annotation_context(design, output):
    """Build annotation-context.json inside OpenROAD from live DB connectivity (D3)."""
    text = (Path(output) / 'annotation.rpt').read_text()
    block = design.getBlock()
    terms = {}
    for inst in block.getInsts():
        for term in inst.getITerms():
            terms[norm(inst.getName() + '/' + term.getMTerm().getName())] = term
    exempt = {}
    for pin in [norm(x) for x in re.findall(r'(?m)^\s+(\S+/\S+)\s*$', text)]:
        if pin not in terms:
            continue
        term = terms[pin]
        net = term.getNet()
        master = term.getInst().getMaster().getName()
        net_name = norm(net.getName()) if net is not None else None
        degree = len(list(net.getITerms())) if net is not None else 0
        has_port = bool(list(net.getBTerms())) if net is not None else False
        reason = _classify_unannotated(pin, master, net_name, degree, has_port)
        if reason is not None:
            exempt[pin] = reason
    write(Path(output) / 'annotation-context.json', {'exempt': exempt})
    return exempt


def annotation_context_from_def(def_path, annotation_text):
    """Derive annotation-context exemptions purely from DEF without OpenROAD (D3)."""
    components, nets, terminals = def_components_and_nets(def_path)
    exempt = {}
    for pin in [norm(x) for x in re.findall(r'(?m)^\s+(\S+/\S+)\s*$', annotation_text)]:
        if '/' not in pin:
            continue
        inst = pin.rsplit('/', 1)[0]
        if inst not in components:
            continue
        master = components[inst]
        net_name = terminals.get(pin)
        terms_on_net = nets[net_name] if net_name is not None else []
        degree = sum(1 for i, _p in terms_on_net if i != 'PIN')
        has_port = any(i == 'PIN' for i, _p in terms_on_net)
        reason = _classify_unannotated(pin, master, net_name, degree, has_port)
        if reason is not None:
            exempt[pin] = reason
    return {'exempt': exempt}


def sta_worker_source_hashes(output, base_sources=None):
    """Hash every STA report plus leaves.tsv, annotation-context.json, and segments.json."""
    output = Path(output)
    hashes = dict(base_sources or {})
    for path in sorted(output.glob('*.rpt')):
        hashes[str(path)] = sha(path)
    for name in ('leaves.tsv', 'annotation-context.json'):
        path = output / name
        require(path.is_file(), 'Missing required STA artifact for hashing: ' + str(path))
        hashes[str(path)] = sha(path)
    seg = output / 'segments.json'
    if seg.is_file():
        hashes[str(seg)] = sha(seg)
    return hashes


def slack(path):
    """Parse OpenSTA report_checks output and return signed worst slack."""
    text = Path(path).read_text()
    require_single_marker(text, path)
    values = [float(x) for x in re.findall(r'^\s*([+-]?[\d.eE]+)\s+slack\s+\((?:MET|VIOLATED)\)', text, re.M)]
    require(values and all(math.isfinite(x) for x in values), 'No signed timing slack: ' + str(path))
    return min(values)


def _baseline_sta_path(root, stage, corner, filename):
    """Resolve baseline STA report from T042-d attempt-d or BASE outputs."""
    base_run = Path(root) / O / 'runs/soc-T052-BASE'
    cand = base_run / stage / 'sta' / corner / filename
    if cand.is_file():
        return cand
    return resolve(root, f'SoC/reports/m6-l2/soc-T042/attempt-d/sta/{corner}/{filename}')


def _read_manifest_and_endpoints(root):
    """Build or verify the 324-root manifest and 1909-pin endpoint table."""
    sources = {}
    def source(name):
        p = resolve(root, name)
        sources[name] = sha(p)
        return p
    def document(name):
        return read(source(name))

    historical = document('SoC/reports/m6-l2/soc-T050/preflight-b0.json')['hashes']
    require(len(historical) == 4, 'Expected exactly four registered T050 inputs')
    for name, rec in historical.items():
        require(sha(source(name)) == rec['expected'], 'T050 input changed: ' + name)
    for suffix, expected in [
        ('state_out.json', '5d3d6e8870d693be3a462cb46309ade7cb2cd5abd1d8359ec0063774f8b7c039'),
        ('soc_top.odb', '6587e8eca8e180bcfd8f7980f43ecb9f8a2fd5a40f6be6b6eb0bb5921d81d915'),
    ]:
        require(sha(source(D + '/36-openroad-repairdesignpostgrt/' + suffix)) == expected, 'd36 pin mismatch')
    exceptions = set(document('SoC/reports/m6-l2/soc-T043/baseline/exceptions.json'))
    expected_exceptions = {
        f'g_{kind}_sram.u_{kind}_ram.g_bank[{bank}].u_macro/{pin}[{bit}]'
        for kind in ['cpu', 'tensor']
        for bank in range(8)
        for pin, width in [('addr0', 9), ('wmask0', 4)]
        for bit in range(width)
    }
    require(exceptions == expected_exceptions, 'Exception identities differ')
    rows = list(csv.DictReader(source('SoC/reports/m6-l2/soc-T042/attempt-d/violations.csv').open()))
    require(all((r['exempt'] == 'True') == (r['check'] == 'slew' and r['pin'] in exceptions) for r in rows), 'Exemption drift')
    selected = [r for r in rows if r['corner'] == 'max_ss_100C_1v60' and r['exempt'] != 'True']
    names = sorted({r['net'] for r in selected})
    data = snapshot(source('SoC/reports/m6-l2/soc-T044-H1/runtime/d42-manifest.json.gz'))
    geometry = document('SoC/reports/m6-l2/soc-T043/baseline/42-soc-repairantennaspostdrt-geometry.json')
    require(
        data['source_sha256'] == geometry['source_odb_sha256'] ==
        sha(source(D + '/42-soc-repairantennaspostdrt/soc_top.odb')),
        'Snapshot provenance differs',
    )
    entries, pins, endpoints, undefined = [], set(), [], []
    for name in names:
        net = data['nets'][name]
        drivers, loads, diodes = [], [], []
        for inst, pin in net['terms']:
            inst = norm(inst)
            cell = data['instances'][inst]
            record = {'pin': inst + '/' + pin, 'master': cell['master']}
            (drivers if cell['pins'][pin]['direction'] == 'OUTPUT' else
             diodes if '__diode_' in cell['master'] else loads).append(record)
            try:
                kind = 'macro_clk0' if cell['macro'] and pin == 'clk0' else 'macro' if cell['macro'] else 'cell'
                endpoints.append({
                    'net': name,
                    'pin': inst + '/' + pin,
                    'kind': kind,
                    'pin_bbox_dbu': cell['pins'][pin]['bbox'],
                    'outline_dbu': cell['bbox'] if cell['macro'] else None,
                    'point_dbu': pin_edge(cell['pins'][pin]['bbox'], cell['bbox'] if cell['macro'] else None),
                })
            except ValueError as e:
                undefined.append({'pin': inst + '/' + pin, 'error': str(e)})
        require(len(drivers) == 1 and not net['ports'], 'Invalid root driver/ports')
        route = geometry['nets'][name]['route']
        require(route['status'] == 'DECODED', 'Unmeasured wire geometry')
        length = sum(route['wire_um_by_layer'].values())
        group = (
            'clock' if net['type'] == 'CLOCK' else
            'macro_output' if data['instances'][drivers[0]['pin'].rsplit('/', 1)[0]]['macro'] else
            'data_long' if length > 600 else 'data_short'
        )
        desc, leaves = descendants(data, name)
        v = {k: sorted(r['pin'] for r in selected if r['net'] == name and r['check'] == k) for k in ['slew', 'cap']}
        pins.update(v['slew'] + v['cap'])
        entries.append({
            'net': name,
            'group': group,
            'driver': drivers[0],
            'functional_loads': loads,
            'diodes': diodes,
            'descendant_nets': desc,
            'functional_leaves': leaves,
            'wire_um': length,
            'violations_max_ss': v,
        })
    text = source(D + '/42-soc-repairantennaspostdrt/soc_top.def').read_text()
    section = re.search(r'^PINS\s+\d+\s*;(.*?)^END PINS', text, re.M | re.S)
    require(section is not None, 'No DEF PINS section')
    io_count, io_total, io_pg = 0, 0, 0
    for statement in section[1].split(';'):
        if not re.match(r'\s*-', statement):
            continue
        io_total += 1
        net = re.search(r'\+ NET (\S+)', statement)
        use = re.search(r'\+ USE (\S+)', statement)
        require(net and use, 'IO lacks net/use')
        if use[1] in ['POWER', 'GROUND']:
            io_pg += 1
        else:
            require(use[1] in ['SIGNAL', 'CLOCK'], 'Unsupported IO signal type')
            box = re.search(r'\+ LAYER \S+\s+\(\s*(-?\d+)\s+(-?\d+)\s*\)\s*\(\s*(-?\d+)\s+(-?\d+)\s*\)', statement)
            placed = re.search(r'\+ (?:FIXED|PLACED)\s+\(\s*(-?\d+)\s+(-?\d+)\s*\)\s+(\S+)', statement)
            require(box and placed and placed[3] == 'N', 'Unsupported IO transform')
            a, b, c, d = map(int, box.groups())
            x, y = map(int, placed.groups()[:2])
            endpoints.append({
                'kind': 'IO',
                'pin': norm(re.match(r'\s*-\s+(\S+)', statement)[1]),
                'net': norm(net[1]),
                'use': use[1],
                'pin_bbox_dbu': [a + x, b + y, c + x, d + y],
                'outline_dbu': None,
                'point_dbu': pin_edge([a + x, b + y, c + x, d + y]),
            })
            io_count += 1
    require(io_count > 0 and io_total == int(re.search(r'^PINS\s+(\d+)', text, re.M)[1]),
            'Incomplete IO collector coverage')
    endpoint_kinds = dict(Counter(x['kind'] for x in endpoints))
    require(set(endpoint_kinds) == {'cell', 'macro', 'macro_clk0', 'IO'}, 'Endpoint kind missing')
    groups = dict(Counter(e['group'] for e in entries))
    require(groups == GROUPS and len(pins) == 620, 'Manifest coverage differs')
    manifest = {
        'status': 'PASS',
        'source_odb_sha256': data['source_sha256'],
        'net_count': len(entries),
        'violating_pin_count': len(pins),
        'groups': groups,
        'nets': entries,
    }
    original = document('SoC/reports/m6-l2/soc-T050/manifest-324.json')
    require(manifest == original, 'Rebuilt manifest differs from historical source')
    return {
        'sources': sources,
        'source': source,
        'document': document,
        'exceptions': exceptions,
        'rows': rows,
        'selected': selected,
        'data': data,
        'manifest': manifest,
        'entries': entries,
        'pins': pins,
        'groups': groups,
        'endpoints': endpoints,
        'endpoint_kinds': endpoint_kinds,
        'io_coverage': {'total': io_total, 'signal_clock': io_count, 'power_ground': io_pg},
        'undefined': undefined,
    }


def b0(root):
    """Rebuild source identities, replay, and pin inputs before any T052 tag starts."""
    root = Path(root).resolve()
    out = root / R
    require(not any(out.rglob('started.json')), 'B0 cannot run after a tag started')
    built = _read_manifest_and_endpoints(root)
    sources = built['sources']
    source = built['source']
    document = built['document']
    exceptions = built['exceptions']
    rows = built['rows']
    selected = built['selected']
    data = built['data']
    manifest = built['manifest']
    entries = built['entries']
    pins = built['pins']
    groups = built['groups']
    endpoints = built['endpoints']
    endpoint_kinds = built['endpoint_kinds']
    undefined = built['undefined']

    state_manifests = {}
    for stage in ['36-openroad-repairdesignpostgrt', '39-openroad-resizertimingpostgrt']:
        state_name = D + '/' + stage + '/state_out.json'
        state = document(state_name)
        comps, net_table, terminal_table = def_components_and_nets(source(state['def']))
        conb_nets = def_conb_nets(comps, terminal_table)
        require(all(terminal_table.get(p) in conb_nets for p in PORT1_UNUSED_ENDPOINTS),
                'Port-1 unused endpoint not constant-tied in ' + stage)
        require(not any(terminal_table.get(p) in conb_nets for p in PORT0_MACRO_INPUTS),
                'Port-0 macro input unexpectedly constant-tied in ' + stage)
        current = []
        for row in entries:
            name = row['net']
            require(name in net_table, 'Pre-DRT anchor missing: ' + name)
            terms = net_table[name]
            functional, current_diodes = [], []
            for inst, pin in terms:
                require(inst != 'PIN' and inst in data['instances'], 'Unknown pre-DRT root endpoint')
                cell = data['instances'][inst]
                require(pin in cell['pins'], 'Unknown pre-DRT pin')
                (current_diodes if '__diode_' in cell['master'] else functional).append(inst + '/' + pin)
            expected = [row['driver']['pin']] + [x['pin'] for x in row['functional_loads']]
            require(set(functional) == set(expected), 'Pre-DRT functional root changed: ' + name)
            require(all(pin in terminal_table for pin in row['functional_leaves']), 'Pre-DRT leaf missing')
            current.append({
                'net': name,
                'group': row['group'],
                'driver': row['driver'],
                'functional_terms': sorted(functional),
                'diodes': sorted(current_diodes),
                'functional_sinks': {pin: terminal_table[pin] for pin in row['functional_leaves']},
            })
        state_manifests[stage.split('-', 1)[0]] = {
            'state': state_name,
            'def': state['def'],
            'net_count': len(current),
            'nets': current,
            'status': 'PASS',
        }
    qu = next(x for x in state_manifests['36']['nets'] if x['net'] == '_16400_')
    require(qu['functional_terms'] == ['_36213_/X', 'wire1563/A'] and not qu['diodes'],
            'State36 sample unexpectedly includes post-DRT loads')
    short = [e for e in entries if e['group'] == 'data_short']
    delay = [e['driver'] for e in short if e['driver']['pin'].rsplit('/', 1)[0] in ['wire1977', 'wire3585', 'hold1936']]
    logic = [e['driver'] for e in short if e['driver'] not in delay]
    require(len(logic) == 16 and len(delay) == 3, 'Whitelist split differs')
    whitelist = {'logic': logic, 'delay_preserved': delay, 'policy': 'same function/pin map; next larger legal drive; audit input cone'}
    frozen_wl = document(R + '/whitelist.json')
    require(whitelist == frozen_wl, 'Rebuilt whitelist differs from frozen T052 whitelist.json')

    base = 'SoC/reports/m6-l2/soc-T044-H1/runtime/runs/soc-T044-H1-2/'
    def reports(directory, filename, marker=None):
        return {c: checks(source(directory + '/' + c + '/' + filename), marker) for c in CORNERS}
    d_chk = reports('SoC/reports/m6-l2/soc-T042/attempt-d/sta', 'checks.rpt')
    cached = reports(base + '02-soc-t044h1baselinesta', 'h1-p2-checks.rpt', 'H1_P2_CHECKS_COMPLETE')
    p2 = reports(base + '15-openroad-stapostpnr', 'h1-p2-checks.rpt', 'H1_P2_CHECKS_COMPLETE')
    vd, vc, vp = [violations(v, exceptions) for v in [d_chk, cached, p2]]
    csv_v = {(r['corner'], r['check'], r['pin']) for r in rows if r['exempt'] != 'True'}
    replay_errors = int(vd != csv_v) + int(vd != vc)
    pairs = []
    for c in CORNERS:
        for i, net in enumerate(['clknet_leaf_69_clk', 'clknet_leaf_459_clk', 'clknet_leaf_461_clk', 'clknet_3_4_0_clk', 'clknet_6_33__leaf_clk']):
            a, b = [
                checks(source(base + stage + '/' + c + '/h1-p2-clock-' + str(i) + '.rpt'), 'H1_P2_CLOCK_COMPLETE ' + net)
                for stage in ['02-soc-t044h1baselinesta', '15-openroad-stapostpnr']
            ]
            pairs.append({'corner': c, 'net': net, **clock_pair(a, b)})
    bank5_pin = 'g_cpu_sram.u_cpu_ram.g_bank[5].u_macro/clk0'
    bank5_reports = []
    for directory in ['SoC/reports/m6-l2/soc-T042/attempt-d/sta', base + '02-soc-t044h1baselinesta']:
        for corner in CORNERS:
            for filename in ['clock.rpt', 'min.rpt']:
                name = directory + '/' + corner + '/' + filename
                report = norm(source(name).read_text())
                bank5_reports.append({
                    'path': name,
                    'target_clk0_present': bank5_pin in report,
                    'bank5_startpoint_or_endpoint': any(
                        'g_bank[5].u_macro' in line
                        for line in report.splitlines()
                        if line.strip().startswith(('Startpoint:', 'Endpoint:'))
                    ),
                })
    locked = snapshot(source('SoC/reports/m6-l2/soc-T045/runtime/runs/soc-T045-1/04-soc-t045repair/locked.json.gz'))
    conflicts = locks(locked, document('SoC/reports/m6-l2/soc-T045/selector.json')['targets'])
    forest = document('SoC/reports/m6-l2/soc-T045/forest-stage07.json')
    intersection = set(forest['drivers']) & set(forest['loads'])
    require(
        len(intersection) == forest['driver_load_overlap'] and
        intersection == {x['load'].rsplit('/', 1)[0] for x in conflicts},
        'Lock intersection differs from runtime conflicts',
    )
    sample_conflicts = locks(data, list(SAMPLES.values()))
    replay = {
        'd_to_d': sorted(vc),
        'd_to_d_new': sorted(vc - vd),
        'd_to_d_missing': sorted(vd - vc),
        'd_to_p2': sorted(vp),
        'd_to_p2_new': sorted(vp - vd),
        'd_to_p2_removed': sorted(vd - vp),
        'clock_pairs': pairs,
        'lock_conflicts': conflicts,
        'sample_conflicts': sample_conflicts,
        'driver_load_intersection': sorted(intersection),
        'endpoint_kinds': endpoint_kinds,
        'io_coverage': built['io_coverage'],
        'undefined': undefined,
        'endpoint_report': R + '/B0/endpoints.json',
        'bank5_baseline': {
            'pin': bank5_pin,
            'latency_ns': None,
            'skew_ns': None,
            'hold_ns': None,
            'reports': bank5_reports,
            'measurement_status': 'CHƯA KIỂM',
            'pending': 'BASE',
        },
        'bank5_status': 'CHƯA KIỂM — chờ BASE',
    }
    for config_path in sorted((baseline_root(root) / D).glob('*/config.json')):
        source(str(config_path.relative_to(baseline_root(root))))
    for stage in [
        '29-openroad-detailedplacement',
        '36-openroad-repairdesignpostgrt',
        '39-openroad-resizertimingpostgrt',
        '42-soc-repairantennaspostdrt',
        '52-openroad-rcx',
    ]:
        state = document(D + '/' + stage + '/state_out.json')
        for view in ['odb', 'def', 'nl', 'pnl', 'sdc']:
            source(state[view])
        for p in walk_paths({k: v for k, v in state.items() if k != 'metrics'}):
            source(p)
        config = document(D + '/' + stage + '/config.json')
        for p in walk_paths(config):
            if re.search(r'\.(lib|lef|tlef)(\.gz)?$', p):
                source(p)
    libs = document('SoC/reports/m6-l2/soc-T043/baseline/liberty-lef.json')
    for p, v in libs['source_manifest'].items():
        require(sha(source(p)) == v['sha256'], 'Library source changed')
    for p in [
        D + '/resolved.json',
        O + '/flow_t040.py',
        O + '/config-T042-d.json',
        O + '/repair_antennas_post_drt.tcl',
        'SoC/reports/m6-l2/soc-T040/image-source-excerpts.txt',
        'SoC/reports/m6-l2/soc-T042/image-source-excerpts.txt',
        'SoC/reports/m6-l2/soc-T042/timing-repair-image-source.txt',
        'SoC/reports/m6-l2/soc-T047/dryrun-sources.json',
        'SoC/reports/m6-l2/soc-T046/source/run_one_net.py',
    ]:
        source(p)
    for p in Path(__file__).parent.glob('*t052*'):
        if p.is_file():
            source(str(p.relative_to(root)))
    for name in ['prediction.md', 'gates.json', 'plan.json']:
        source(R + '/' + name)
    for name, value in [
        ('manifest-324.json', manifest),
        ('B0/replay.json', replay),
        ('B0/endpoints.json', {'counts': endpoint_kinds, 'undefined': undefined, 'endpoints': endpoints}),
        ('B0/state-manifests.json', state_manifests),
    ]:
        write(out / name, value)
        source(R + '/' + name)
    write(out / 'input-hashes.json', sources)
    m = {
        'roots': len(entries),
        'pins': len(pins),
        'slew': sum(r['check'] == 'slew' for r in selected),
        'cap': sum(r['check'] == 'cap' for r in selected),
        'exceptions_slew': len(exceptions),
        **{k + '_roots': groups[g] for k, g in [('long', 'data_long'), ('short', 'data_short'), ('macro', 'macro_output'), ('clock', 'clock')]},
        'logic_whitelist': len(logic),
        'delay_preserved': len(delay),
        'd_to_d_tuples': len(vc),
        'd_to_d_new': len(vc - vd),
        'p2_tuples': len(vp),
        'p2_new': len(vp - vd),
        'p2_new_pins': len({x[2] for x in vp - vd}),
        'historical_clock_pairs': len(pairs),
        'historical_clock_unknown': sum(x.get('status') == 'UNKNOWN' for x in pairs),
        'historical_clock_name_sets_missing': sum('reference_check_pins' not in x or 'measured_check_pins' not in x for x in pairs),
        'lock_conflicts_audited': len(conflicts),
        'undefined_endpoints': len(undefined),
        'input_errors': 0,
        'replay_errors': replay_errors + len(sample_conflicts),
        'unknown': len(undefined),
    }
    measured_sources = {n: h for n, h in sources.items() if not Path(n).is_absolute()}
    measured_sources[R + '/input-hashes.json'] = sha(out / 'input-hashes.json')
    return finish(root, 'B0', m, measured_sources)


def _metric_gate(phase, key):
    """Map metric name to gate index list H1..H9."""
    if phase == 'B0':
        return [8]
    if key in ['unknown', 'coverage_missing', 'marker_hash_errors', 'annotation_errors'] or key.endswith('_corners'):
        return [1]
    if key in ['new_v', 'grt_new_v', 'samples_new_v', 'model_new_v']:
        return [2, 7] if key == 'samples_new_v' else [2]
    if key in ['antenna', 'drt_drc', 'disconnected', 'open']:
        return [4]
    if key in ['placement_errors', 'pg_errors', 'topology_errors', 'equivalence_errors', 'waypoint_audit_errors', 'grt_overflow']:
        return [5]
    if key.startswith(('residual_upper_',)):
        return [9]
    if key.startswith(('model_', 'reproduced_', 'reduction_', 'calibrated_', 'full2_')):
        return [7, 8] if key.startswith('reproduced_') else [7]
    if key in ['parent_errors', 'inherited_metrics_used', 'baseline_mutations', 'topology_spef_errors']:
        return [8]
    if key in ['corners', 'clock_edges'] or (key.endswith('_ns') and not key.startswith('load_diode_')):
        return [3, 6] if phase in ['C600', 'QC', 'G40'] else [3]
    if key.startswith(('segment_', 'inserted_buffer_', 'root_count', 'stub_', 'macro_', 'load_diode_')):
        return [6]
    return [1]


def _check_rule(key, x, op, bound):
    """Return True iff scalar x satisfies operator and bound with IEEE-754 eq tolerance."""
    if op == 'le' and '_delta_' not in key and x < 0:
        return False
    if op == 'eq':
        if type(bound) is float:
            return math.isclose(float(x), bound, rel_tol=0.0, abs_tol=1e-9)
        return x == bound
    if op == 'le':
        return x <= bound
    if op == 'ge':
        return x >= bound
    raise ValueError('Unsupported operator: ' + str(op))


def finish(root, phase, metrics, sources, extra=None):
    """Score metrics against gates.json contract and write measure.json + verdict.json."""
    contract = read(root / R / 'gates.json')
    rules = contract['metrics'][phase]
    missing, failed = [], []
    # Evaluate all metrics except 'unknown' first so unknown reflects exact missing facts.
    for key, (op, bound) in rules.items():
        if key == 'unknown':
            continue
        x = metrics.get(key)
        integer = op == 'eq' and type(bound) is int
        if type(x) not in [int, float] or not math.isfinite(x) or (integer and (type(x) is not int or x < 0)):
            metrics[key] = None
            missing.append(key)
        elif not _check_rule(key, x, op, bound):
            failed.append({'metric': key, 'actual': x, 'op': op, 'bound': bound})
    # codexA requirement: enforce annotation_errors on BASE even though gates.json omits it.
    if 'annotation_errors' in metrics and 'annotation_errors' not in rules and 'guide_annotation_errors' not in rules:
        ann_val = metrics.get('annotation_errors')
        if type(ann_val) is not int or ann_val < 0:
            metrics['annotation_errors'] = None
            missing.append('annotation_errors')
        elif ann_val != 0:
            failed.append({'metric': 'annotation_errors', 'actual': ann_val, 'op': 'eq', 'bound': 0})
    has_errors = bool(extra and extra.get('errors'))
    existing_unknown = metrics.get('unknown') if type(metrics.get('unknown')) is int and metrics['unknown'] >= 0 else 0
    if missing:
        metrics['unknown'] = max(existing_unknown, len(missing))
    elif has_errors and type(metrics.get('unknown')) is not int:
        metrics['unknown'] = None
        missing.append('unknown')
    if 'unknown' in rules:
        u_val = metrics.get('unknown')
        if type(u_val) is not int or u_val < 0:
            metrics['unknown'] = None
            if 'unknown' not in missing:
                missing.append('unknown')
        elif u_val != rules['unknown'][1]:
            failed.append({'metric': 'unknown', 'actual': u_val, 'op': 'eq', 'bound': rules['unknown'][1]})
    verdict_unknown = len(missing) if missing else (metrics['unknown'] if type(metrics.get('unknown')) is int else 1)
    status = 'CANNOT-VERIFY' if (missing or has_errors or verdict_unknown > 0) else ('FAIL' if failed else 'PASS')
    names = sorted(sources)
    value = {
        'phase': phase,
        'metrics': metrics,
        'sources': sources,
        'missing': missing,
        'failed': failed,
        'measurement_status': 'CHƯA KIỂM' if (missing or has_errors) else 'MEASURED',
        **(extra or {}),
    }
    applicable = contract['applies'][phase]
    def gate_status(i):
        if i not in applicable:
            return 'CHUA-KIEM'
        if any(i in _metric_gate(phase, k) for k in missing):
            return 'CANNOT-VERIFY'
        if any(i in _metric_gate(phase, x['metric']) for x in failed):
            return 'FAIL'
        if i == 1 and (has_errors or verdict_unknown > 0):
            return 'CANNOT-VERIFY'
        if i == 7 and phase == 'G40' and type(metrics.get('model_unknown')) is int and metrics['model_unknown'] > 0:
            return 'CANNOT-VERIFY'
        if i == 9 and phase == 'G40' and (metrics.get('residual_upper_slew') is None or metrics.get('residual_upper_cap') is None):
            return 'CANNOT-VERIFY'
        return 'PASS'
    verdict = {
        'phase': phase,
        'status': status,
        'unknown': verdict_unknown,
        'gates': {'H' + str(i): {'status': gate_status(i), 'sources': names if i in applicable else []} for i in range(1, 10)},
        'reasons': {'missing': missing, 'numeric_failures': failed},
    }
    write(root / R / phase / 'measure.json', value)
    write(root / R / phase / 'verdict.json', verdict)
    return value


def _pin_file(root, p, sources, expected_inputs):
    """Pin a file path into repo-relative sources and validate external PDK inputs."""
    p = Path(p)
    b_root = baseline_root(root)
    pdk = pdk_root().resolve()
    if p.is_relative_to(root):
        sources[str(p.relative_to(root))] = sha(p)
    elif p.resolve().is_relative_to(b_root):
        rel = str(p.resolve().relative_to(b_root))
        require(rel.startswith(BASELINE_PREFIXES), 'External baseline outside allowed prefixes: ' + rel)
        sources[rel] = sha(p)
    else:
        require(p.resolve().is_relative_to(pdk), 'Evidence outside repo/PDK: ' + str(p))
        matches = [h for n, h in expected_inputs.items() if resolve(root, n).resolve() == p.resolve()]
        require(matches and all(h == sha(p) for h in matches), 'External source not pinned: ' + str(p))
    return p


def _expected_inputs_map(root):
    """Load frozen input hashes from input-hashes.json or plan.json."""
    ih_path = root / R / 'input-hashes.json'
    if ih_path.is_file():
        return read(ih_path)
    plan = read(root / R / 'plan.json')
    return plan.get('input_hashes', {})


def _validate_worker_hashes(root, phase, worker_doc, directory, sources, expected_inputs):
    """Verify worker.json source_hashes and require leaves.tsv and annotation-context.json."""
    worker_hashes = worker_doc.get('source_hashes')
    if not isinstance(worker_hashes, dict) or not worker_hashes:
        return 1
    bad = 0
    resolved_map = {}
    for src_name, expected_sha in worker_hashes.items():
        if not (isinstance(expected_sha, str) and re.fullmatch(r'[0-9a-f]{64}', expected_sha)):
            bad += 1
            continue
        p = resolve(root, src_name, phase)
        _pin_file(root, p, sources, expected_inputs)
        if sha(p) != expected_sha:
            bad += 1
        resolved_map[p.resolve()] = expected_sha
    required_files = [directory / 'leaves.tsv', directory / 'annotation-context.json',
                      directory / 'coverage.rpt', directory / 'annotation.rpt']
    for name in ['min', 'max', 'checks', 'resetn-min', 'resetn-max',
                 'bank5_launch-min', 'bank5_launch-max', 'bank5_capture-min', 'bank5_capture-max',
                 'macro-min', 'macro-max']:
        required_files.append(directory / (name + '.rpt'))
    for req_file in required_files:
        key = req_file.resolve()
        if key not in resolved_map or not req_file.is_file() or sha(req_file) != resolved_map[key]:
            bad += 1
    return bad


def _load_worker_def_context(root, phase, worker_doc):
    """Load DEF components, nets, terminals, and conb nets from worker.json if DEF is pinned."""
    for src_name in worker_doc.get('source_hashes', {}):
        if src_name.endswith('.def'):
            def_path = resolve(root, src_name, phase)
            components, nets, terminals = def_components_and_nets(def_path)
            return components, nets, terminals, def_conb_nets(components, terminals)
    return None, None, None, None


def collect(root, phase):
    """Reduce completed raw files; never interpret a producer's PASS as a count."""
    root = Path(root).resolve()
    folder = root / R / phase
    require((folder / 'started.json').is_file() and (folder / 'finished.json').is_file(), 'Tag was not completed')
    raw = root / O / 'runs' / ('dry-T052' if phase == 'dry' else 'soc-T052-' + phase)
    metrics = {k: None for k in read(root / R / 'gates.json')['metrics'][phase]}
    sources, errors = {}, []
    expected_inputs = _expected_inputs_map(root)

    def pin(p):
        return _pin_file(root, p, sources, expected_inputs)

    def attempt(fn):
        try:
            fn()
        except (ValueError, OSError, KeyError, TypeError) as e:
            errors.append(str(e))

    def audit():
        doc = read(pin(raw / 'observations.json'))
        require(doc['phase'] == phase and doc['complete'] in COMPLETE_MARKERS, 'Wrong/incomplete observation context')
        for category, rows in doc['comparisons'].items():
            require(rows and all(set(x) >= {'subject', 'expected', 'observed'} for x in rows), 'Empty/invalid audit')
            if category in metrics:
                metrics[category] = sum(x['expected'] != x['observed'] for x in rows)
        for name, expected_sha in doc['source_hashes'].items():
            require(sha(pin(resolve(root, name, phase))) == expected_sha, 'Raw report source hash differs')
        if phase == 'dry':
            ids = doc['flow_ids']
            metrics['hook_occurrences'] = ids.count('SoC.InsertChannelWaypoints')
            metrics['post_drt_antenna_occurrences'] = ids.count('SoC.RepairAntennasPostDRT')

    attempt(audit)

    def report_integrity():
        worker_files = sorted(raw.rglob('sta/*/worker.json'))
        require(worker_files, 'No completed STA workers')
        marker_errors, coverage_missing, annotation_errors = [], [], []
        for worker in worker_files:
            doc = read(pin(worker))
            directory = worker.parent
            require(doc['complete'] in COMPLETE_MARKERS, 'STA completion marker missing')
            marker_errors.append(_validate_worker_hashes(root, phase, doc, directory, sources, expected_inputs))
            cmds_path = directory / 'commands.tcl'
            if cmds_path.is_file():
                cmds_txt = cmds_path.read_text()
                if re.search(r'get_pins\s+\{\*?u_macro\*\}', cmds_txt):
                    coverage_missing.append(True)
                    errors.append('Deprecated D1 macro selector without "/" in ' + str(cmds_path))
            components, nets, def_terminals, conb_nets = _load_worker_def_context(root, phase, doc)
            coverage_text = pin(directory / 'coverage.rpt').read_text()
            cov_res = check_setup_coverage(coverage_text, def_terminals, conb_nets)
            coverage_missing.append(cov_res['missing_count'] > 0)
            for name in [
                'min', 'max', 'checks', 'resetn-min', 'bank5_launch-min', 'bank5_launch-max',
                'bank5_capture-min', 'bank5_capture-max', 'macro-min', 'macro-max', 'resetn-max',
            ]:
                path = pin(directory / (name + '.rpt'))
                text = path.read_text()
                try:
                    require_single_marker(text, path)
                    marker_errors.append(0)
                except ValueError:
                    marker_errors.append(1)
                if name != 'checks':
                    coverage_missing.append(not re.search(r'^\s*Startpoint:', text, re.M))
            table = list(csv.DictReader(pin(directory / 'leaves.tsv').open(), delimiter='\t'))
            universe = set(doc['clock_sink_universe'])
            require(universe and len(universe) == len(doc['clock_sink_universe']), 'Clock sink universe malformed')
            for edge in ['rise', 'fall']:
                edge_pins = [x['pin'] for x in table if x['edge'] == edge]
                coverage_missing.append(set(edge_pins) != universe or len(edge_pins) != len(set(edge_pins)))
            bank5 = 'g_cpu_sram.u_cpu_ram.g_bank[5].u_macro/clk0'
            coverage_missing.append(bank5 not in universe)
            annotation = pin(directory / 'annotation.rpt').read_text()
            matches = re.findall(r'(?im)^Found (\d+) (?:partially )?unannotated drivers\.', annotation)
            require(len(matches) == 2 and int(matches[1]) == 0, 'Incomplete/partial parasitic annotation')
            ctx = read(pin(directory / 'annotation-context.json'))
            unannotated = {norm(x) for x in re.findall(r'(?m)^\s+(\S+/\S+)\s*$', annotation)}
            require(len(unannotated) == int(matches[0]), 'Unparsed annotation driver names')
            require(set(ctx['exempt']) <= unannotated, 'Annotation context contains unreported drivers')
            for name, reason in ctx['exempt'].items():
                require(reason in ['constant-driver', 'unconnected-dummy-output'], 'Invalid annotation exemption')
                if components is not None:
                    inst = name.rsplit('/', 1)[0]
                    require(inst in components, 'Exempt driver not in DEF components: ' + name)
                    master = components[inst]
                    net_name = def_terminals.get(name)
                    terms_on_net = nets[net_name] if net_name is not None else []
                    expected_reason = _classify_unannotated(
                        name, master, net_name,
                        sum(1 for i, _p in terms_on_net if i != 'PIN'),
                        any(i == 'PIN' for i, _p in terms_on_net),
                    )
                    require(expected_reason == reason, 'Invalid DEF annotation exemption for ' + name)
            annotation_errors.append(len(unannotated - set(ctx['exempt'])))
        metrics['marker_hash_errors'] = sum(marker_errors)
        metrics['coverage_missing'] = sum(int(bool(x)) for x in coverage_missing)
        total_ann = sum(annotation_errors)
        # Always record annotation_errors (required on BASE even when omitted from gates.json).
        metrics['annotation_errors'] = total_ann
        if 'guide_annotation_errors' in metrics:
            metrics['guide_annotation_errors'] = total_ann

    if phase != 'dry':
        attempt(report_integrity)

    def native_metrics():
        def native(slug, key):
            paths = list(raw.glob('*-' + slug + '/or_metrics_out.json'))
            require(len(paths) == 1, 'No unique fresh native report: ' + slug)
            pairs = json.loads(pin(paths[0]).read_text(), object_pairs_hook=list)
            values = [v for k, v in pairs if k == key]
            require(values, 'Missing fresh native metric: ' + key)
            return finite(values[-1])
        if phase not in ['dry', 'BASE']:
            paths = list(raw.glob('*-openroad-resizertimingpostgrt/openroad-resizertimingpostgrt.log'))
            require(len(paths) == 1, 'No fresh post-GRT log')
            text = pin(paths[0]).read_text()
            tables = text.split('[INFO GRT-0096] Final congestion report:')[1:]
            require(tables, 'No final GRT congestion table')
            values = []
            for table in tables:
                match = re.search(r'^Total\s+\d+\s+\d+\s+[\d.]+%\s+(\d+)\s*/\s*(\d+)\s*/\s*(\d+)', table, re.M)
                require(match, 'Incomplete GRT congestion table')
                values.append(int(match[3]))
            metrics['grt_overflow'] = max(values)
        if phase in SAMPLES:
            for key, slug, src_key in [
                ('antenna', 'openroad-checkantennas-1', 'antenna__violating__nets'),
                ('drt_drc', 'soc-repairantennaspostdrt', 'route__drc_errors'),
                ('disconnected', 'odb-reportdisconnectedpins', 'design__disconnected_pin__count'),
                ('open', 'odb-reportdisconnectedpins', 'design__critical_disconnected_pin__count'),
            ]:
                try:
                    value = native(slug, src_key)
                    require(value.is_integer() and value >= 0, 'Invalid measured native count')
                    metrics[key] = int(value)
                except (ValueError, OSError, KeyError, TypeError) as e:
                    errors.append(key + ': ' + str(e))

    if phase not in ['dry', 'BASE']:
        attempt(native_metrics)

    expected = [rc + '_' + p for rc in (['nom'] if phase in ['C600', 'G40'] else ['min', 'nom', 'max']) for p in PVT]
    if phase not in ['dry', 'BASE']:
        def timing():
            setup, hold, leaves = {}, {}, {}
            for c in expected:
                for mode, result, suffixes in [
                    ('max', setup, ['max', 'resetn-max', 'bank5_launch-max', 'bank5_capture-max', 'macro-max']),
                    ('min', hold, ['min', 'resetn-min', 'bank5_launch-min', 'bank5_capture-min', 'macro-min']),
                ]:
                    try:
                        result[c] = min(slack(pin(raw / 'sta' / c / (sfx + '.rpt'))) for sfx in suffixes)
                    except (ValueError, OSError, KeyError, TypeError) as e:
                        errors.append(c + '/' + mode + ': ' + str(e))
                try:
                    table = list(csv.DictReader(pin(raw / 'sta' / c / 'leaves.tsv').open(), delimiter='\t'))
                    require(table, 'No clock leaves')
                    leaves[c] = table
                except (ValueError, OSError, KeyError, TypeError) as e:
                    errors.append(c + '/leaves: ' + str(e))
            metrics['corners'] = len(set(setup) & set(hold) & set(leaves))
            if setup:
                metrics['setup_min_ns'] = min(setup.values())
            if hold:
                metrics['hold_min_ns'] = min(hold.values())
            metrics['clock_edges'] = len({x['edge'] for v in leaves.values() for x in v})
            if phase in ['C600', 'G40']:
                metrics['tt_setup_ns'] = setup.get('nom_' + PVT[0])
                metrics['tt_hold_ns'] = hold.get('nom_' + PVT[0])
                metrics['ff_hold_ns'] = hold.get('nom_' + PVT[2])
                try:
                    metrics['ss_resetn_hold_ns'] = slack(pin(raw / 'sta' / ('nom_' + PVT[1]) / 'resetn-min.rpt'))
                except (ValueError, OSError) as e:
                    errors.append(str(e))
            base = read(pin(root / R / 'BASE' / 'clock-leaves.json'))
            latency_delta, skew_delta, ss_max, nom_ss_max, tt_rise = [], [], [], [], []
            for c, table in leaves.items():
                for edge in ['rise', 'fall']:
                    current = {x['pin']: finite(float(x['latency_ns'])) for x in table if x['edge'] == edge}
                    old = base['d39' if phase in ['C600', 'G40'] else 'd42'][c][edge]
                    require(current and set(current) == set(old), 'Clock sink coverage changed')
                    latency_delta.append(max(current.values()) - max(old.values()))
                    skew_delta.append((max(current.values()) - min(current.values())) - (max(old.values()) - min(old.values())))
                    if '_ss_' in c:
                        ss_max.append(max(current.values()))
                    if c == 'nom_' + PVT[1]:
                        nom_ss_max.append(max(current.values()))
                    if c == 'nom_' + PVT[0] and edge == 'rise':
                        tt_rise.append(max(current.values()))
            require(latency_delta and skew_delta and nom_ss_max, 'Incomplete clock corner coverage')
            metrics['latency_delta_max_ns'] = max(latency_delta)
            metrics['skew_delta_max_ns'] = max(skew_delta)
            metrics['nom_ss_leaf_latency_max_ns'] = max(nom_ss_max)
            metrics['ss_leaf_latency_max_ns'] = max(ss_max)
            if tt_rise:
                metrics['tt_rise_latency_ns'] = max(tt_rise)

        attempt(timing)

        def electrical():
            exceptions = set(read(pin(resolve(root, 'SoC/reports/m6-l2/soc-T043/baseline/exceptions.json'))))
            require(len(exceptions) == 208, 'Exception list differs')
            cur = {c: checks(pin(raw / 'sta' / c / 'checks.rpt'), 'ANY_COMPLETE') for c in expected}
            base_raw = root / O / 'runs/soc-T052-BASE'
            old = {
                c: checks(pin(base_raw / ('d39' if phase == 'G40' else 'd42') / 'sta' / c / 'checks.rpt'), 'ANY_COMPLETE')
                for c in expected
            }
            metrics['grt_new_v' if phase == 'G40' else 'new_v'] = len(violations(cur, exceptions) - violations(old, exceptions))

        if phase in ['QS', 'QU', 'QC', 'G40']:
            attempt(electrical)

        if phase in SAMPLES:
            def segments():
                doc = read(pin(raw / 'segments.json'))
                rows = doc['segments']
                require(rows and all(x['loads'] for x in rows), 'Empty segment coverage')
                require(set(doc['roots']) == {SAMPLES[phase]}, 'Wrong sample root')
                metrics.update(
                    root_count=len(doc['roots']),
                    inserted_buffer_count=len(doc['inserted_buffers']),
                    segment_coverage_missing=len(set(doc['required_nets']) - {x['net'] for x in rows}),
                    segment_cap_max_pf=max(finite(x['wire_pf']) + sum(finite(v) for v in x['pin_diode_pf'])
                                           for x in rows if not x['macro_stub']),
                    segment_cap_limit_ratio_max=max((finite(x['wire_pf']) + sum(finite(v) for v in x['pin_diode_pf'])) /
                                                    min(0.2, finite(x['liberty_limit_pf']))
                                                    for x in rows if not x['macro_stub']),
                    load_diode_slew_ss_max_ns=max(finite(v) for x in rows for v in x['slew_ss_ns']),
                    segment_length_max_um=max(finite(x['wire_um']) for x in rows),
                )
                if phase == 'QS':
                    stub = [x for x in rows if x['macro_stub']]
                    require(len(stub) == 1, 'Missing unique macro stub')
                    metrics.update(
                        stub_um=finite(stub[0]['wire_um']),
                        macro_cap_pf=finite(stub[0]['wire_pf']) + sum(finite(v) for v in stub[0]['pin_diode_pf']),
                        macro_limit_pf=finite(stub[0]['liberty_limit_pf']),
                    )

            attempt(segments)

    if phase == 'BASE':
        def baseline():
            clock = {}
            for stage, corners in [('d36', ['nom_' + p for p in PVT]), ('d39', ['nom_' + p for p in PVT]), ('d42', CORNERS)]:
                clock[stage] = {}
                for c in corners:
                    for mode in ['min', 'max']:
                        slack(pin(raw / stage / 'sta' / c / (mode + '.rpt')))
                    table = list(csv.DictReader(pin(raw / stage / 'sta' / c / 'leaves.tsv').open(), delimiter='\t'))
                    clock[stage][c] = {
                        edge: {x['pin']: finite(float(x['latency_ns'])) for x in table if x['edge'] == edge}
                        for edge in ['rise', 'fall']
                    }
                    require(all(clock[stage][c].values()), 'Missing clock edge')
                metrics[stage + ('_rcx_corners' if stage == 'd42' else '_grt_corners')] = len(clock[stage])
            write(folder / 'clock-leaves.json', clock)
            pin(folder / 'clock-leaves.json')
            metrics['clock_edges'] = 2

        attempt(baseline)

    extra = {'parent_hashes': read(pin(folder / 'started.json'))['parent_hashes'], 'errors': errors}
    lifecycle = read(pin(folder / 'finished.json'))
    if not (type(lifecycle.get('exit')) is int and lifecycle['exit'] == 0 and
            all(lifecycle.get(k) is False for k in ['timed_out', 'oom_killed', 'kernel_oom', 'c5_stopped']) and
            lifecycle.get('container_stopped') is True and lifecycle.get('reason') is None and
            type(lifecycle.get('peak_rss_mb')) in [int, float] and lifecycle['peak_rss_mb'] > 0):
        errors.append('CHƯA KIỂM — lifecycle/exit/OOM/RSS incomplete or failed')

    if phase == 'C600':
        def checkpoint():
            configs = [p for p in raw.glob('*-openroad-repairdesignpostgrt/config.json')
                       if read(p)['meta']['step'] == 'OpenROAD.RepairDesignPostGRT']
            require(len(configs) == 1, 'No unique producing RepairDesignPostGRT')
            p = configs[0].parent / 'state_out.json'
            state = read(pin(p))
            pin(configs[0])
            for fmt in ['odb', 'def', 'nl', 'pnl', 'sdc']:
                view = resolve(root, state[fmt], phase)
                require(view.parent == p.parent, 'Checkpoint view from another step')
                pin(view)
            cts = list(raw.glob('*-openroad-cts/config.json'))
            require(len(cts) == 1 and read(pin(cts[0]))['CTS_CLK_MAX_WIRE_LENGTH'] == 600, 'CTS600 config missing')
            from insert_t052 import map_def_sinks
            mapping = map_def_sinks(resolve(root, state['def'], phase), read(root / R / 'manifest-324.json'))
            extra['checkpoint36'] = str(p.relative_to(root))
            mapping.update(checkpoint36=extra['checkpoint36'], mapping_algorithm=read(root / R / 'plan.json')['mapping_algorithm'])
            write(folder / 'sink-map.json', mapping)
            extra['sink_map'] = str(pin(folder / 'sink-map.json').relative_to(root))

        attempt(checkpoint)

    if phase == 'G40':
        attempt(lambda: model(root, raw, metrics, sources))

    if not errors and all(v is not None for k, v in metrics.items() if k != 'unknown'):
        metrics['unknown'] = 0
    return finish(root, phase, metrics, sources, extra)


def _site_center_dbu(site):
    """Return center coordinate [x, y] in DBU of a site dict."""
    if 'bbox' in site and len(site['bbox']) == 4:
        a, b, c, d = site['bbox']
        return [(a + c) / 2.0, (b + d) / 2.0]
    return [float(site['x']), float(site['y'])]


def _pin_coords_from_context(root, sources):
    """Load baseline endpoint DBU coordinates from B0/endpoints.json if present."""
    ep_path = root / R / 'B0/endpoints.json'
    require(ep_path.is_file(), 'Missing B0/endpoints.json for geometry envelope verification')
    sources[str(ep_path.relative_to(root))] = sha(ep_path)
    ep_doc = read(ep_path)
    coords = {}
    for row in ep_doc['endpoints']:
        if row['kind'] != 'IO':
            coords[norm(row['pin'])] = [float(row['point_dbu'][0]), float(row['point_dbu'][1])]
    return coords


def _audit_live_subtree_nets(branch_net, buffers, terminal_nets):
    """Return (subtree_nets, subtree_terminals, ordered_buffers) rooted at branch_net."""
    by_in = defaultdict(list)
    for rec in buffers:
        by_in[norm(rec['input_net'])].append(rec)
    todo = [norm(branch_net)]
    seen_nets, root_bufs = set(), []
    while todo:
        net = todo.pop()
        if net in seen_nets:
            continue
        seen_nets.add(net)
        for rec in by_in.get(net, []):
            root_bufs.append(rec)
            todo.append(norm(rec['output_net']))
    subtree_pins = {pin for pin, net in terminal_nets.items() if net in seen_nets}
    return seen_nets, subtree_pins, root_bufs


def _segment_span_um(src_pt, dst_pt):
    """Return Manhattan distance in microns from DBU endpoints."""
    return (abs(dst_pt[0] - src_pt[0]) + abs(dst_pt[1] - src_pt[1])) / 1000.0


def _check_envelope_for_root(row, mapping_row, root_bufs, root_swaps, terminal_nets, audit_insts,
                             pin_coords, grt_slew_count, grt_cap_count, max_span_limit_um):
    """Check whether a G40 root satisfies its calibrated sample mechanism envelope."""
    grp = row['group']
    if grp in ('macro_output', 'data_long', 'clock'):
        if not root_bufs:
            return False, f'{grp}: no inserted buffer'
        if grp == 'macro_output' and len(root_bufs) != 1:
            return False, 'macro_output: expected single buf_2 stage'
        if grt_slew_count > 0 or grt_cap_count > 0:
            return False, f'{grp}: nonzero G40 GRT violation ({grt_slew_count}S/{grt_cap_count}C)'
        # Verify surviving buffer locations & connectivity from post-39 audit.
        net_driver_pt = {}
        drv_pin = norm(row['driver']['pin'])
        if mapping_row['branch'] == norm(row['net']) and drv_pin in pin_coords:
            net_driver_pt[norm(mapping_row['branch'])] = pin_coords[drv_pin]
        elif norm(mapping_row['branch']) in [norm(b['input_net']) for b in root_bufs]:
            # Clock branch driver coordinate from audit instance location if needed.
            drv_pins = [p for p, n in terminal_nets.items() if n == norm(mapping_row['branch']) and p.endswith(('/X', '/Y'))]
            if drv_pins and drv_pins[0] in pin_coords:
                net_driver_pt[norm(mapping_row['branch'])] = pin_coords[drv_pins[0]]
            elif drv_pins:
                inst_name = drv_pins[0].rsplit('/', 1)[0]
                if inst_name in audit_insts:
                    loc = audit_insts[inst_name][1]
                    net_driver_pt[norm(mapping_row['branch'])] = [float(loc[0]), float(loc[1])]
        for rec in root_bufs:
            inst = norm(rec['instance'])
            if inst not in audit_insts:
                return False, f'{grp}: buffer missing post-39 audit ({inst})'
            obs = audit_insts[inst]
            if obs[0] != rec['master'] or obs[1] != [rec['site']['x'], rec['site']['y']] or obs[2] != rec['site']['orient']:
                return False, f'{grp}: buffer moved/resized post-39 ({inst})'
            if terminal_nets.get(inst + '/A') != norm(rec['input_net']) or terminal_nets.get(inst + '/X') != norm(rec['output_net']):
                return False, f'{grp}: buffer connectivity changed ({inst})'
            net_driver_pt[norm(rec['output_net'])] = _site_center_dbu(rec['site'])
        if grp == 'macro_output':
            rec = root_bufs[0]
            if drv_pin not in pin_coords:
                return False, 'macro_output: missing driver pin coordinate'
            stub_um = _segment_span_um(pin_coords[drv_pin], _site_center_dbu(rec['site']))
            if stub_um > 25.0:
                return False, f'macro_output: stub_um={stub_um:.2f} > 25.0'
            out_pt = _site_center_dbu(rec['site'])
            for lp in rec['loads']:
                lp_norm = norm(lp)
                pt = pin_coords.get(lp_norm)
                if pt is None:
                    inst_name = lp_norm.rsplit('/', 1)[0]
                    if inst_name in audit_insts:
                        pt = [float(x) for x in audit_insts[inst_name][1]]
                if pt is None or _segment_span_um(out_pt, pt) > max_span_limit_um:
                    return False, f'macro_output: downstream span exceeds {max_span_limit_um} um'
        else:
            for rec in root_bufs:
                if len(rec['loads']) > 12:
                    return False, f'{grp}: segment fanout {len(rec["loads"])} > 12'
                buf_pt = _site_center_dbu(rec['site'])
                in_net = norm(rec['input_net'])
                if in_net in net_driver_pt:
                    if _segment_span_um(net_driver_pt[in_net], buf_pt) > max_span_limit_um:
                        return False, f'{grp}: upstream span > {max_span_limit_um} um'
                for lp in rec['loads']:
                    lp_norm = norm(lp)
                    pt = pin_coords.get(lp_norm)
                    if pt is None:
                        inst_name = lp_norm.rsplit('/', 1)[0]
                        if inst_name in audit_insts:
                            pt = [float(x) for x in audit_insts[inst_name][1]]
                    if pt is None or _segment_span_um(buf_pt, pt) > max_span_limit_um:
                        return False, f'{grp}: segment span > {max_span_limit_um} um'
        return True, 'matched calibrated envelope'
    # data_short is intentionally NOT calibrated by {QS, QU, QC}; keep conservative ceiling.
    return False, 'data_short uncalibrated by {QS,QU,QC}; retain conservative RCX ceiling'


def model(root, raw, metrics, sources):
    """Evaluate D5 honestly: mechanism-envelope calibration from {QS, QU, QC} + G40.

    Unlike T051, this model does not demand >= 2 calibration samples per fine
    5-tuple class from three single-root runs. However, it NEVER turns missing
    calibration into PASS:
      - Missing or non-PASS QS/QU/QC leaves that group's roots UNKNOWN and
        blocks full1 (residual_upper = None, model_unknown > 0).
      - Unsampled data_short (19 roots, 54 slew) stays marked UNVERIFIED_RCX and
        retains its conservative max(base_RCX, G40_GRT) ceiling inside
        residual_upper_slew/cap so it counts directly against the <= 60 H9 gate.
    """
    manifest_path = root / R / 'manifest-324.json'
    if manifest_path.is_file():
        manifest = read(manifest_path)
        sources[str(manifest_path.relative_to(root))] = sha(manifest_path)
    else:
        built = _read_manifest_and_endpoints(root)
        manifest = built['manifest']
        sources.update({k: v for k, v in built['sources'].items() if not Path(k).is_absolute()})

    exceptions = set(read(resolve(root, 'SoC/reports/m6-l2/soc-T043/baseline/exceptions.json')))
    base_max_ss_path = _baseline_sta_path(root, 'd42', 'max_ss_100C_1v60', 'checks.rpt')
    base_max_ss = checks(base_max_ss_path, 'ANY_COMPLETE' if 'soc-T052-BASE' in str(base_max_ss_path) else None)
    if base_max_ss_path.is_relative_to(root):
        sources[str(base_max_ss_path.relative_to(root))] = sha(base_max_ss_path)
    base_v = violations({'max_ss_100C_1v60': base_max_ss}, exceptions)
    base_repro_slew = {p for _c, k, p in base_v if k == 'slew'}
    base_repro_cap = {p for _c, k, p in base_v if k == 'cap'}
    metrics['reproduced_slew'] = len(base_repro_slew)
    metrics['reproduced_cap'] = len(base_repro_cap)

    hooks = list(raw.glob('*-soc-insertchannelwaypoints/insertion.json'))
    require(len(hooks) == 1, 'Missing G40 insertion.json')
    insertion = read(hooks[0])
    sources[str(hooks[0].relative_to(root))] = sha(hooks[0])

    audit_path = raw / 'audits/openroad-resizertimingpostgrt/worker.json'
    require(audit_path.is_file(), 'Missing G40 post-39 audit worker.json')
    audit_doc = read(audit_path)
    sources[str(audit_path.relative_to(root))] = sha(audit_path)
    terminal_nets = {norm(k): norm(v) if v is not None else None for k, v in audit_doc['terminal_nets'].items()}
    audit_insts = {norm(k): v for k, v in audit_doc['instances'].items()}

    g40_nom_ss_path = raw / 'sta/nom_ss_100C_1v60/checks.rpt'
    g40_nom_ss = checks(g40_nom_ss_path, 'ANY_COMPLETE')
    sources[str(g40_nom_ss_path.relative_to(root))] = sha(g40_nom_ss_path)
    g40_v = violations({'nom_ss_100C_1v60': g40_nom_ss}, exceptions)
    g40_v_by_pin = defaultdict(set)
    for _c, kind, pin in g40_v:
        g40_v_by_pin[pin].add(kind)

    pin_coords = _pin_coords_from_context(root, sources)

    # Check calibration sample phases {QS, QU, QC}; missing/non-PASS blocks calibrated group.
    sample_status = {}
    samples_new_v = 0
    samples_all_checked = True
    for s_phase, s_root in SAMPLES.items():
        m_path = root / R / s_phase / 'measure.json'
        v_path = root / R / s_phase / 'verdict.json'
        seg_path = root / O / 'runs' / ('soc-T052-' + s_phase) / 'segments.json'
        chk_path = root / O / 'runs' / ('soc-T052-' + s_phase) / 'sta/max_ss_100C_1v60/checks.rpt'
        if not (m_path.is_file() and v_path.is_file() and seg_path.is_file() and chk_path.is_file()):
            sample_status[s_phase] = {'calibrated': False, 'status': 'UNKNOWN', 'reason': 'Missing sample evidence'}
            samples_all_checked = False
            continue
        for sp in (m_path, v_path, seg_path, chk_path):
            sources[str(sp.relative_to(root))] = sha(sp)
        m_doc = read(m_path)
        v_doc = read(v_path)
        seg_doc = read(seg_path)
        require(m_doc['phase'] == s_phase and v_doc['phase'] == s_phase, 'Wrong sample phase')
        s_new_v = m_doc['metrics'].get('new_v')
        if type(s_new_v) is int and s_new_v >= 0:
            samples_new_v += s_new_v
        else:
            samples_all_checked = False
        s_checks = checks(chk_path, 'ANY_COMPLETE')
        s_viol = violations({'max_ss_100C_1v60': s_checks}, exceptions)
        # Check if any sample segment pins still violate at max_ss_100C_1v60.
        seg_pins = set()
        for seg in seg_doc['segments']:
            seg_pins.update(norm(p) for p in seg['loads'])
        # Also verify sample root driver pin and inserted buffer pins are clean.
        sample_manifest_row = next(r for r in manifest['nets'] if r['net'] == s_root)
        seg_pins.add(norm(sample_manifest_row['driver']['pin']))
        for buf_name in seg_doc['inserted_buffers']:
            seg_pins.add(norm(buf_name) + '/A')
            seg_pins.add(norm(buf_name) + '/X')
        sample_root_violations = sorted((k, p) for _c, k, p in s_viol if p in seg_pins)
        ok = (v_doc['status'] == 'PASS' and v_doc['unknown'] == 0 and not sample_root_violations)
        sample_status[s_phase] = {
            'calibrated': ok,
            'status': v_doc['status'],
            'sample_root': s_root,
            'sample_root_violations': sample_root_violations,
            'new_v': s_new_v,
        }

    # Optional explicit verified RCX calibration override for data_short in model-input.json.
    optional_data_short_calibrated = False
    model_input_path = root / R / 'model-input.json'
    if model_input_path.is_file():
        sources[str(model_input_path.relative_to(root))] = sha(model_input_path)
        mi = read(model_input_path)
        ds_cal = mi.get('data_short_calibration')
        if isinstance(ds_cal, dict) and ds_cal.get('verified') is True and ds_cal.get('measure_path'):
            mp = resolve(root, ds_cal['measure_path'])
            sources[str(mp.relative_to(root))] = sha(mp)
            optional_data_short_calibrated = True

    observed_map = {norm(r['anchor']): r for r in insertion['mapping']}
    buffers = insertion['buffers']
    swaps_by_inst = {norm(s['instance']): s for s in insertion.get('swaps', [])}
    group_to_sample = {v: k for k, v in SAMPLE_GROUPS.items()}

    all_subtree_pins = set()
    results = []
    full2_plan = {}
    for row in manifest['nets']:
        anchor = row['net']
        grp = row['group']
        m_row = observed_map[norm(anchor)]
        subtree_nets, subtree_pins, root_bufs = _audit_live_subtree_nets(m_row['branch'], buffers, terminal_nets)
        all_subtree_pins.update(subtree_pins)
        base_s = len(row['violations_max_ss']['slew'])
        base_c = len(row['violations_max_ss']['cap'])
        grt_s = sum(1 for p in subtree_pins if 'slew' in g40_v_by_pin.get(p, ()))
        grt_c = sum(1 for p in subtree_pins if 'cap' in g40_v_by_pin.get(p, ()))
        drv_inst = row['driver']['pin'].rsplit('/', 1)[0]
        root_swaps = [swaps_by_inst[drv_inst]] if drv_inst in swaps_by_inst else []

        if grp in group_to_sample:
            s_phase = group_to_sample[grp]
            cal = sample_status[s_phase]
            if not cal['calibrated']:
                results.append({
                    'anchor': anchor,
                    'group': grp,
                    'base_slew': base_s,
                    'base_cap': base_c,
                    'grt_slew': grt_s,
                    'grt_cap': grt_c,
                    'upper_slew': None,
                    'upper_cap': None,
                    'status': 'UNKNOWN',
                    'reason': f'Calibration sample {s_phase} missing or not PASS',
                })
                full2_plan[anchor] = None
                continue
            env_ok, env_reason = _check_envelope_for_root(
                row, m_row, root_bufs, root_swaps, terminal_nets, audit_insts,
                pin_coords, grt_s, grt_c, 680.0,
            )
            if env_ok:
                up_s, up_c, st = 0, 0, 'ENVELOPE_CALIBRATED'
                action = 'none (envelope calibrated clean via ' + s_phase + ')'
            else:
                up_s, up_c, st = max(base_s, grt_s), max(base_c, grt_c), 'CONSERVATIVE_RESIDUAL'
                action = f'full2: repair {grp} residual ({env_reason})'
            results.append({
                'anchor': anchor,
                'group': grp,
                'base_slew': base_s,
                'base_cap': base_c,
                'grt_slew': grt_s,
                'grt_cap': grt_c,
                'upper_slew': up_s,
                'upper_cap': up_c,
                'status': st,
                'reason': env_reason,
            })
            full2_plan[anchor] = action
        else:
            # data_short: uncalibrated by {QS, QU, QC}; keep conservative ceiling unless explicitly calibrated.
            if optional_data_short_calibrated and grt_s == 0 and grt_c == 0:
                up_s, up_c, st = 0, 0, 'ENVELOPE_CALIBRATED'
                action = 'none (explicit data_short RCX calibration clean)'
                reason = 'explicit data_short calibration clean'
            else:
                up_s, up_c, st = max(base_s, grt_s), max(base_c, grt_c), 'UNVERIFIED_RCX_CONSERVATIVE_CEILING'
                action = f'full2: verify data_short {drv_inst} under full1 RCX9; repair residual if max_ss > 0'
                reason = 'uncalibrated by {QS,QU,QC}; retain max(base_RCX, G40_GRT) ceiling'
            results.append({
                'anchor': anchor,
                'group': grp,
                'base_slew': base_s,
                'base_cap': base_c,
                'grt_slew': grt_s,
                'grt_cap': grt_c,
                'upper_slew': up_s,
                'upper_cap': up_c,
                'status': st,
                'reason': reason,
            })
            full2_plan[anchor] = action

    # Any G40 GRT violations outside the 324 live subtrees are collateral additions.
    collateral_slew = sorted(p for _c, k, p in g40_v if k == 'slew' and p not in all_subtree_pins and p not in base_repro_slew)
    collateral_cap = sorted(p for _c, k, p in g40_v if k == 'cap' and p not in all_subtree_pins and p not in base_repro_cap)

    model_unknown = sum(1 for x in results if x['upper_slew'] is None or x['upper_cap'] is None)
    calibrated_phases = sum(1 for v in sample_status.values() if v['calibrated'])

    group_summary = {}
    for grp in GROUPS:
        sel = [x for x in results if x['group'] == grp]
        miss = sum(1 for x in sel if x['upper_slew'] is None or x['upper_cap'] is None)
        group_summary[grp] = {
            'roots': len(sel),
            'unknown': miss,
            'base_slew': sum(x['base_slew'] for x in sel),
            'base_cap': sum(x['base_cap'] for x in sel),
            'grt_slew': sum(x['grt_slew'] for x in sel),
            'grt_cap': sum(x['grt_cap'] for x in sel),
            'upper_slew': None if miss else sum(x['upper_slew'] for x in sel),
            'upper_cap': None if miss else sum(x['upper_cap'] for x in sel),
        }

    if model_unknown == 0:
        residual_upper_slew = sum(x['upper_slew'] for x in results) + len(collateral_slew)
        residual_upper_cap = sum(x['upper_cap'] for x in results) + len(collateral_cap)
        reduction_slew = 351 - residual_upper_slew
        reduction_cap = 284 - residual_upper_cap
    else:
        residual_upper_slew = None
        residual_upper_cap = None
        reduction_slew = None
        reduction_cap = None

    timing_clock_errs = 0
    for tk in ('coverage_missing', 'marker_hash_errors', 'placement_errors', 'pg_errors',
               'topology_errors', 'equivalence_errors', 'waypoint_audit_errors', 'grt_overflow',
               'guide_annotation_errors', 'inherited_metrics_used', 'parent_errors', 'flow_id_errors'):
        if metrics.get(tk) not in (0,):
            timing_clock_errs += 1
    if metrics.get('setup_min_ns') is None or metrics['setup_min_ns'] < 4.0:
        timing_clock_errs += 1
    if metrics.get('hold_min_ns') is None or metrics['hold_min_ns'] < 0.02:
        timing_clock_errs += 1
    if metrics.get('nom_ss_leaf_latency_max_ns') is None or metrics['nom_ss_leaf_latency_max_ns'] > 7.5:
        timing_clock_errs += 1
    if metrics.get('skew_delta_max_ns') is None or metrics['skew_delta_max_ns'] > 0.25:
        timing_clock_errs += 1

    full1_eligible = (
        model_unknown == 0 and
        calibrated_phases == 3 and
        samples_all_checked and
        samples_new_v == 0 and
        metrics.get('grt_new_v') == 0 and
        timing_clock_errs == 0 and
        residual_upper_slew is not None and residual_upper_slew <= 60 and
        residual_upper_cap is not None and residual_upper_cap <= 60 and
        reduction_slew is not None and reduction_slew >= 150 and
        reduction_cap is not None and reduction_cap >= 150
    )

    doc = {
        'schema': 'T052-d5-model-v1',
        'samples': sample_status,
        'calibrated_sample_phases': calibrated_phases,
        'roots': results,
        'groups': group_summary,
        'unknown': model_unknown,
        'collateral_slew': collateral_slew,
        'collateral_cap': collateral_cap,
        'residual_upper_slew': residual_upper_slew,
        'residual_upper_cap': residual_upper_cap,
        'reduction_slew': reduction_slew,
        'reduction_cap': reduction_cap,
        'full2_plan': full2_plan,
        'full1_eligible': full1_eligible,
        'full1_recommendation': (
            'ELIGIBLE_FOR_QUAN_APPROVAL' if full1_eligible else
            'BLOCKED_CHUA_KIEM' if model_unknown > 0 else 'BLOCKED_THRESHOLD_FAIL'
        ),
        'measurement_status': 'CHƯA KIỂM' if model_unknown else 'MEASURED',
    }
    model_out = root / R / 'model-324.json'
    write(model_out, doc)
    sources[str(model_out.relative_to(root))] = sha(model_out)

    metrics.update(
        model_roots=len(results),
        calibrated_sample_phases=calibrated_phases,
        model_unknown=model_unknown,
        samples_new_v=samples_new_v if samples_all_checked else None,
        model_coverage_missing=324 - len(results),
        full2_plan_missing=sum(1 for v in full2_plan.values() if not v),
        model_timing_clock_errors=timing_clock_errs,
        reduction_slew=reduction_slew,
        reduction_cap=reduction_cap,
        residual_upper_slew=residual_upper_slew,
        residual_upper_cap=residual_upper_cap,
    )
    return doc


def verify_readonly(root):
    """Run read-only verification against real T042-d, PDK, and frozen T052 files."""
    root = Path(root).resolve()
    plan = read(root / R / 'plan.json')
    gates = read(root / R / 'gates.json')
    whitelist = read(root / R / 'whitelist.json')
    require(gates['schema'] == 'T052-gates-v1', 'Unexpected T052 gates schema')

    # Verify every pinned input hash in plan.json['input_hashes']
    pinned = plan.get('input_hashes', {})
    require(len(pinned) > 0, 'plan.json missing frozen input_hashes')
    checked_inputs = 0
    for name, expected_sha in pinned.items():
        p = resolve(root, name)
        actual_sha = sha(p)
        require(actual_sha == expected_sha, f'Frozen input hash mismatch: {name}: {actual_sha} != {expected_sha}')
        checked_inputs += 1

    # Rebuild 324 manifest, 620 pins, 208 exceptions, 1909 endpoints, and check whitelist
    built = _read_manifest_and_endpoints(root)
    short = [e for e in built['entries'] if e['group'] == 'data_short']
    delay = [e['driver'] for e in short if e['driver']['pin'].rsplit('/', 1)[0] in ['wire1977', 'wire3585', 'hold1936']]
    logic = [e['driver'] for e in short if e['driver'] not in delay]
    require({'logic': logic, 'delay_preserved': delay, 'policy': whitelist['policy']} == whitelist,
            'T052 whitelist mismatch against manifest-324')

    # Check real d36 and d42 DEFs for D2 (160 port-1 constant ties, 0 port-0 ties) and D3 (512 dout1_unused degree-1)
    def_stats = {}
    for stg in ['36-openroad-repairdesignpostgrt', '42-soc-repairantennaspostdrt']:
        def_path = resolve(root, f'{D}/{stg}/soc_top.def')
        comps, nets, terms = def_components_and_nets(def_path)
        conb = def_conb_nets(comps, terms)
        port1_tied = sum(1 for p in PORT1_UNUSED_ENDPOINTS if terms.get(p) in conb)
        port0_tied = sum(1 for p in PORT0_MACRO_INPUTS if terms.get(p) in conb)
        require(port1_tied == 160 and port0_tied == 0, f'Port-1/0 tie mismatch on {stg}')
        dout1_deg1 = sum(
            1 for p in DOUT1_UNUSED_DRIVERS
            if p in terms and len(nets[terms[p]]) == 1 and nets[terms[p]][0][0] != 'PIN'
        )
        require(dout1_deg1 == 512, f'Expected 512 degree-1 dout1 nets on {stg}, got {dout1_deg1}')
        def_stats[stg] = {'components': len(comps), 'nets': len(nets), 'port1_tied': port1_tied, 'port0_tied': port0_tied, 'dout1_deg1': dout1_deg1}

    # Test D2 against real T042-d check_setup text (reconstructed from saved attempt-d/sta/max_ss_100C_1v60/checks.rpt tail)
    raw_rpt = resolve(root, 'SoC/reports/m6-l2/soc-T042/attempt-d/sta/max_ss_100C_1v60/checks.rpt').read_text()
    idx = raw_rpt.find('Warning: There are 160 unconstrained endpoints.')
    require(idx != -1, 'Expected 160 unconstrained endpoints in attempt-d checks.rpt')
    cov_sample = raw_rpt[idx:] + '\nT052_COMPLETE\n'
    d2_real = check_setup_coverage(cov_sample, terms, conb)
    require(d2_real['missing_count'] == 0 and d2_real['port1_exempt_count'] == 160, 'D2 failed on real T042-d check_setup')

    # Test D3 against real annotation section from attempt-d/sta/max_ss_100C_1v60/checks.rpt
    ann_start = raw_rpt.find('Found 1059 unannotated drivers.')
    ann_end = raw_rpt.find('Found 0 partially unannotated drivers.')
    require(ann_start != -1 and ann_end > ann_start, 'Expected 1059 unannotated drivers in attempt-d checks.rpt')
    ann_section = raw_rpt[ann_start:ann_end + len('Found 0 partially unannotated drivers.\n')]
    d3_real = annotation_context_from_def(resolve(root, f'{D}/42-soc-repairantennaspostdrt/soc_top.def'), ann_section)
    unann_pins = {norm(x) for x in re.findall(r'(?m)^\s+(\S+/\S+)\s*$', ann_section)}
    require(len(unann_pins) == 1059 and len(d3_real['exempt']) == 1059 and set(d3_real['exempt']) == unann_pins,
            'D3 failed to account for all 1059 unannotated drivers on real d42')
    dout1_exempt = sum(1 for p in d3_real['exempt'] if p in DOUT1_UNUSED_DRIVERS)
    conb_exempt = sum(1 for _p, r in d3_real['exempt'].items() if r == 'constant-driver')
    clkload_exempt = sum(
        1 for p, r in d3_real['exempt'].items()
        if r == 'unconnected-dummy-output' and p not in DOUT1_UNUSED_DRIVERS
    )
    require(dout1_exempt == 512 and conb_exempt == 160 and clkload_exempt == 387,
            'Unexpected D3 breakdown on real d42')

    summary = {
        'status': 'PASS',
        'frozen_inputs_verified': checked_inputs,
        'roots': len(built['entries']),
        'pins': len(built['pins']),
        'slew': sum(r['check'] == 'slew' for r in built['selected']),
        'cap': sum(r['check'] == 'cap' for r in built['selected']),
        'exceptions_slew': len(built['exceptions']),
        'endpoints': len(built['endpoints']),
        'endpoint_kinds': built['endpoint_kinds'],
        'undefined_endpoints': len(built['undefined']),
        'def_checks': def_stats,
        'd2_real_port1_exempt': d2_real['port1_exempt_count'],
        'd2_real_unexpected': len(d2_real['unexpected_pins']),
        'd3_real_unannotated': len(unann_pins),
        'd3_real_conb_constant': conb_exempt,
        'd3_real_clkload_open': clkload_exempt,
        'd3_real_dout1_unused': dout1_exempt,
        'd3_real_unexplained': len(unann_pins - set(d3_real['exempt'])),
        'macro_pin_selector': MACRO_PIN_SELECTOR,
    }
    return summary


def _make_checks_rpt(path, violations_list=(), marker='T052_COMPLETE'):
    """Write a synthetic OpenSTA checks.rpt fixture."""
    lines = ['max slew', '']
    for kind, pin, limit, actual, slack_val in violations_list:
        if kind == 'slew':
            status = 'VIOLATED' if actual > limit else 'MET'
            lines.append(f'{pin} {limit:.6f} {actual:.6f} {slack_val:.6f} ({status})')
    lines.extend(['', 'max capacitance', ''])
    for kind, pin, limit, actual, slack_val in violations_list:
        if kind == 'cap':
            status = 'VIOLATED' if actual > limit else 'MET'
            lines.append(f'{pin} {limit:.6f} {actual:.6f} {slack_val:.6f} ({status})')
    lines.extend(['', marker])
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text('\n'.join(lines) + '\n')


def _make_timing_rpt(path, slack_val, marker='T052_COMPLETE'):
    """Write a synthetic timing report with Startpoint and signed slack."""
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(f'Startpoint: _reg0_ (rising edge)\nEndpoint: _reg1_\n  {slack_val:.6f} slack ({"MET" if slack_val >= 0 else "VIOLATED"})\n{marker}\n')


def _make_minimal_def(path, extra_terms_on_dout1=False):
    """Write a minimal valid DEF covering 1 conb_1, 1 u_macro port1+dout1, and 1 port0 pin."""
    dout1_terms = '( g_cpu_sram.u_cpu_ram.g_bank[0].u_macro dout1[0] )'
    if extra_terms_on_dout1:
        dout1_terms += ' ( _buf0_ A )'
    p1_comps = ['g_cpu_sram.u_cpu_ram.g_bank[0].u_macro sky130_sram_2kbyte_1rw1r_32x512_8',
                'conb_p1 sky130_fd_sc_hd__conb_1',
                'cell_0 sky130_fd_sc_hd__buf_2']
    if extra_terms_on_dout1:
        p1_comps.append('_buf0_ sky130_fd_sc_hd__buf_1')
    lines = [
        'VERSION 5.8 ;',
        'DESIGN soc_top ;',
        f'COMPONENTS {len(p1_comps)} ;',
    ] + [f'- {c} + PLACED ( 0 0 ) N ;' for c in p1_comps] + [
        'END COMPONENTS',
        'NETS 3 ;',
        '- net_p1_const ( conb_p1 HI ) ' +
        ' '.join(f'( g_cpu_sram.u_cpu_ram.g_bank[0].u_macro addr1[{i}] )' for i in range(9)) +
        ' ( g_cpu_sram.u_cpu_ram.g_bank[0].u_macro csb1 ) ;',
        '- g_cpu_sram.u_cpu_ram.g_bank[0].dout1_unused[0] ' + dout1_terms + ' ;',
        '- net_p0_real ( cell_0 X ) ( g_cpu_sram.u_cpu_ram.g_bank[0].u_macro addr0[0] ) ;',
        'END NETS',
        'END DESIGN',
    ]
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text('\n'.join(lines) + '\n')


def _populate_sta_dir(sta_dir, def_path, leaves_sinks, setup_slack=5.0, hold_slack=0.1,
                      latency_base=2.5, unannotated_pins=(), exempt_map=None,
                      coverage_txt=None, cmd_txt=None, include_leaves_hash=True,
                      include_ann_ctx_hash=True, checks_violations=()):
    """Create a complete synthetic STA corner directory for offline fixture tests."""
    sta_dir = Path(sta_dir)
    sta_dir.mkdir(parents=True, exist_ok=True)
    for name in ('min', 'resetn-min', 'bank5_launch-min', 'bank5_capture-min', 'macro-min'):
        _make_timing_rpt(sta_dir / (name + '.rpt'), hold_slack)
    for name in ('max', 'resetn-max', 'bank5_launch-max', 'bank5_capture-max', 'macro-max'):
        _make_timing_rpt(sta_dir / (name + '.rpt'), setup_slack)
    _make_checks_rpt(sta_dir / 'checks.rpt', checks_violations)
    if coverage_txt is None:
        p1_list = '\n'.join('  ' + p for p in sorted(PORT1_UNUSED_ENDPOINTS))
        coverage_txt = f'Warning: There are 160 unconstrained endpoints.\n{p1_list}\nT052_COMPLETE\n'
    (sta_dir / 'coverage.rpt').write_text(coverage_txt)
    ann_lines = [f'Found {len(unannotated_pins)} unannotated drivers.'] + [' ' + p for p in unannotated_pins] + ['Found 0 partially unannotated drivers.']
    (sta_dir / 'annotation.rpt').write_text('\n'.join(ann_lines) + '\n')
    write(sta_dir / 'annotation-context.json', {'exempt': exempt_map or {}})
    if cmd_txt is not None:
        (sta_dir / 'commands.tcl').write_text(cmd_txt)
    with (sta_dir / 'leaves.tsv').open('w') as f:
        f.write('pin\tedge\tclock\tlatency_ns\n')
        for idx, pin in enumerate(leaves_sinks):
            for edge, off in (('rise', 0.0), ('fall', 0.1)):
                f.write(f'{pin}\t{edge}\tclk\t{latency_base + off + idx * 0.01:.6f}\n')
    base_hashes = {str(def_path): sha(def_path)}
    hashes = sta_worker_source_hashes(sta_dir, base_hashes)
    if not include_leaves_hash:
        hashes.pop(str(sta_dir / 'leaves.tsv'), None)
    if not include_ann_ctx_hash:
        hashes.pop(str(sta_dir / 'annotation-context.json'), None)
    write(sta_dir / 'worker.json', {
        'complete': 'T052_COMPLETE',
        'clock_sink_universe': list(leaves_sinks),
        'source_hashes': hashes,
    })


def self_test(real_root):
    """Run comprehensive offline fixture tests covering D1, D2, D3, codexA, D5, and Hop2 thresholds."""
    real_root = Path(real_root).resolve()
    gates_doc = read(real_root / R / 'gates.json')
    wl_doc = read(real_root / R / 'whitelist.json')
    manifest_real = read(real_root / 'SoC/reports/m6-l2/soc-T050/manifest-324.json')
    tests_run = []

    def check(label, cond):
        if not cond:
            raise AssertionError('Self-test failed: ' + label)
        tests_run.append(label)

    # 1. D1 test: selector syntax + reject old selector in commands.tcl
    groups = sta_target_groups()
    check('D1 macro selector uses {*u_macro/*}', groups['macro'] == '-through [get_pins {*u_macro/*}]')
    check('D1 rejects old selector without slash', '*u_macro*}' not in groups['macro'])

    # 2. D2 tests: 160 port-1 OK; port-0 leak caught even if count==160; non-constant port-1 caught; extra warning caught
    p1_sorted = sorted(PORT1_UNUSED_ENDPOINTS)
    cov_160_ok = 'Warning: There are 160 unconstrained endpoints.\n' + '\n'.join('  ' + p for p in p1_sorted) + '\nT052_COMPLETE\n'
    res_ok = check_setup_coverage(cov_160_ok)
    check('D2 160 port-1 unconstrained accepted', res_ok['missing_count'] == 0 and res_ok['port1_exempt_count'] == 160)

    cov_port0_sub = 'Warning: There are 160 unconstrained endpoints.\n' + '\n'.join(
        '  ' + p for p in (p1_sorted[:-1] + ['g_cpu_sram.u_cpu_ram.g_bank[0].u_macro/addr0[0]'])
    ) + '\nT052_COMPLETE\n'
    res_p0 = check_setup_coverage(cov_port0_sub)
    check('D2 port-0 substitution caught despite count==160',
          res_p0['missing_count'] == 1 and res_p0['unexpected_pins'] == ['g_cpu_sram.u_cpu_ram.g_bank[0].u_macro/addr0[0]'])

    cov_extra_warn = cov_160_ok.replace('T052_COMPLETE', 'Warning: There are 1 clocks with missing period.\nT052_COMPLETE')
    check('D2 extra warning caught', check_setup_coverage(cov_extra_warn)['missing_count'] == 1)

    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        def_ok = tmp / 'ok.def'
        _make_minimal_def(def_ok, extra_terms_on_dout1=False)
        comps, nets, terms = def_components_and_nets(def_ok)
        conb = def_conb_nets(comps, terms)
        # Bank[0] port-1 pins tied to conb; bank[1] addr1[0] NOT tied to conb in this minimal DEF
        cov_bank0 = 'Warning: There are 10 unconstrained endpoints.\n' + '\n'.join(
            f'  g_cpu_sram.u_cpu_ram.g_bank[0].u_macro/{p}' for p in ([f'addr1[{i}]' for i in range(9)] + ['csb1'])
        ) + '\nT052_COMPLETE\n'
        check('D2 DEF constant-tie check passes for conb-tied port1',
              check_setup_coverage(cov_bank0, terms, conb)['missing_count'] == 0)
        cov_bad_p1 = 'Warning: There are 1 unconstrained endpoints.\n  g_cpu_sram.u_cpu_ram.g_bank[1].u_macro/addr1[0]\nT052_COMPLETE\n'
        check('D2 DEF constant-tie check rejects non-constant port1',
              check_setup_coverage(cov_bad_p1, terms, conb)['missing_count'] == 1)

        # 3. D3 tests: degree-1 dout1_unused exempted; loaded dout1 / dout0 / logic output NOT exempted
        ann_ok = 'Found 2 unannotated drivers.\n conb_p1/HI\n g_cpu_sram.u_cpu_ram.g_bank[0].u_macro/dout1[0]\nFound 0 partially unannotated drivers.\n'
        ctx_ok = annotation_context_from_def(def_ok, ann_ok)
        check('D3 exempts conb + degree-1 dout1_unused',
              ctx_ok['exempt'] == {
                  'conb_p1/HI': 'constant-driver',
                  'g_cpu_sram.u_cpu_ram.g_bank[0].u_macro/dout1[0]': 'unconnected-dummy-output',
              })
        def_loaded = tmp / 'loaded_dout1.def'
        _make_minimal_def(def_loaded, extra_terms_on_dout1=True)
        ann_loaded = 'Found 2 unannotated drivers.\n cell_0/X\n g_cpu_sram.u_cpu_ram.g_bank[0].u_macro/dout1[0]\nFound 0 partially unannotated drivers.\n'
        ctx_loaded = annotation_context_from_def(def_loaded, ann_loaded)
        check('D3 refuses to exempt loaded dout1 or logic cell output', ctx_loaded['exempt'] == {})

    # 4. Full collect() + finish() fixtures for BASE (codexA #1 & #2), C600/QS/QU/QC (Req 3), and G40 (D5)
    with tempfile.TemporaryDirectory() as td:
        froot = Path(td)
        rep_dir = froot / R
        rep_dir.mkdir(parents=True)
        write(rep_dir / 'gates.json', gates_doc)
        write(rep_dir / 'whitelist.json', wl_doc)
        write(rep_dir / 'manifest-324.json', manifest_real)
        # Create minimal exceptions + B0 endpoints for fixture
        exc_file = froot / 'SoC/reports/m6-l2/soc-T043/baseline/exceptions.json'
        write(exc_file, sorted(
            f'g_{kind}_sram.u_{kind}_ram.g_bank[{bank}].u_macro/{pin}[{bit}]'
            for kind in ['cpu', 'tensor'] for bank in range(8)
            for pin, w in [('addr0', 9), ('wmask0', 4)] for bit in range(w)
        ))
        write(rep_dir / 'plan.json', {'mapping_algorithm': {'file': O + '/insert_t052.py', 'sha256': '0' * 64, 'function': 'map_by_functional_sinks'},
                                      'input_hashes': {}})
        # Build B0/endpoints.json covering every driver/leaf pin in manifest-324 with tight coordinates
        ep_list = []
        seen_ep = set()
        for idx, r in enumerate(manifest_real['nets']):
            for x in [r['driver']] + r['functional_loads']:
                key = (r['net'], x['pin'])
                if key not in seen_ep:
                    seen_ep.add(key)
                    ep_list.append({'net': r['net'], 'pin': x['pin'], 'kind': 'cell',
                                    'pin_bbox_dbu': [100000, 100000, 100200, 100200],
                                    'outline_dbu': None, 'point_dbu': [100100.0, 100100.0]})
        write(rep_dir / 'B0/endpoints.json', {'counts': {'cell': len(ep_list)}, 'undefined': [], 'endpoints': ep_list})

        # Create clean DEF + baseline d42 checks.rpt with exact 351 slew / 284 cap from manifest-324
        def_fix = froot / 'fixture.def'
        _make_minimal_def(def_fix, extra_terms_on_dout1=False)
        base_viols = []
        for r in manifest_real['nets']:
            for p in r['violations_max_ss']['slew']:
                base_viols.append(('slew', p, 0.75, 0.90, -0.15))
            for p in r['violations_max_ss']['cap']:
                base_viols.append(('cap', p, 0.20, 0.25, -0.05))
        sinks = ['g_cpu_sram.u_cpu_ram.g_bank[5].u_macro/clk0', '_ff0_/CLK']

        def write_lifecycle(phase):
            pdir = rep_dir / phase
            pdir.mkdir(parents=True, exist_ok=True)
            write(pdir / 'started.json', {'parent_hashes': {}})
            write(pdir / 'finished.json', {
                'exit': 0, 'timed_out': False, 'oom_killed': False,
                'kernel_oom': False, 'c5_stopped': False, 'container_stopped': True,
                'reason': None, 'peak_rss_mb': 256.0,
            })

        # 4a. BASE PASS + codexA checks
        write_lifecycle('BASE')
        base_raw = froot / O / 'runs/soc-T052-BASE'
        p1_cov = 'Warning: There are 10 unconstrained endpoints.\n' + '\n'.join(
            f'  g_cpu_sram.u_cpu_ram.g_bank[0].u_macro/{p}' for p in ([f'addr1[{i}]' for i in range(9)] + ['csb1'])
        ) + '\nT052_COMPLETE\n'
        base_obs = {'phase': 'BASE', 'complete': 'T052_COMPLETE', 'source_hashes': {},
                    'comparisons': {'baseline_mutations': [{'subject': 'a', 'expected': '1', 'observed': '1'}],
                                    'topology_spef_errors': [{'subject': 'b', 'expected': '1', 'observed': '1'}]}}
        write(base_raw / 'observations.json', base_obs)
        for stg, clist in [('d36', ['nom_' + p for p in PVT]), ('d39', ['nom_' + p for p in PVT]), ('d42', CORNERS)]:
            for c in clist:
                _populate_sta_dir(
                    base_raw / stg / 'sta' / c, def_fix, sinks,
                    latency_base=2.5 if stg != 'd42' else 2.8,
                    unannotated_pins=['conb_p1/HI', 'g_cpu_sram.u_cpu_ram.g_bank[0].u_macro/dout1[0]'],
                    exempt_map={'conb_p1/HI': 'constant-driver',
                                'g_cpu_sram.u_cpu_ram.g_bank[0].u_macro/dout1[0]': 'unconnected-dummy-output'},
                    coverage_txt=p1_cov,
                    cmd_txt='report_checks -through [get_pins {*u_macro/*}]\n',
                    checks_violations=base_viols if (stg == 'd42' and c == 'max_ss_100C_1v60') else (),
                )
        with patch.dict(os.environ, {'T052_BASELINE_ROOT': str(froot)}):
            base_res = collect(froot, 'BASE')
        check('BASE PASS + codexA annotation_errors==0 recorded despite omitted from gates.json',
              base_res['metrics']['annotation_errors'] == 0 and read(rep_dir / 'BASE/verdict.json')['status'] == 'PASS')

        # 4b. codexA #1: unexplained annotation on BASE MUST FAIL H1 even though BASE gates.json omits guide_annotation_errors
        _populate_sta_dir(
            base_raw / 'd36/sta/nom_tt_025C_1v80', def_fix, sinks,
            unannotated_pins=['cell_0/X'], exempt_map={}, coverage_txt=p1_cov,
        )
        with patch.dict(os.environ, {'T052_BASELINE_ROOT': str(froot)}):
            base_bad_ann = collect(froot, 'BASE')
        v_bad_ann = read(rep_dir / 'BASE/verdict.json')
        check('codexA #1: BASE unexplained annotation fails H1',
              base_bad_ann['metrics']['annotation_errors'] == 1 and
              v_bad_ann['status'] == 'FAIL' and v_bad_ann['gates']['H1']['status'] == 'FAIL')

        # 4c. codexA #2: missing leaves.tsv or annotation-context.json in worker.json['source_hashes'] fails marker_hash_errors
        _populate_sta_dir(
            base_raw / 'd36/sta/nom_tt_025C_1v80', def_fix, sinks,
            unannotated_pins=['conb_p1/HI'], exempt_map={'conb_p1/HI': 'constant-driver'},
            coverage_txt=p1_cov, include_leaves_hash=False,
        )
        with patch.dict(os.environ, {'T052_BASELINE_ROOT': str(froot)}):
            base_miss_lh = collect(froot, 'BASE')
        check('codexA #2a: omitting leaves.tsv from worker.json fails marker_hash_errors',
              base_miss_lh['metrics']['marker_hash_errors'] >= 1 and
              read(rep_dir / 'BASE/verdict.json')['status'] == 'FAIL')

        _populate_sta_dir(
            base_raw / 'd36/sta/nom_tt_025C_1v80', def_fix, sinks,
            unannotated_pins=['conb_p1/HI'], exempt_map={'conb_p1/HI': 'constant-driver'},
            coverage_txt=p1_cov, include_ann_ctx_hash=False,
        )
        with patch.dict(os.environ, {'T052_BASELINE_ROOT': str(froot)}):
            base_miss_ac = collect(froot, 'BASE')
        check('codexA #2b: omitting annotation-context.json from worker.json fails marker_hash_errors',
              base_miss_ac['metrics']['marker_hash_errors'] >= 1 and
              read(rep_dir / 'BASE/verdict.json')['status'] == 'FAIL')

        # Restore and tamper leaves.tsv without updating worker.json
        _populate_sta_dir(
            base_raw / 'd36/sta/nom_tt_025C_1v80', def_fix, sinks,
            unannotated_pins=['conb_p1/HI'], exempt_map={'conb_p1/HI': 'constant-driver'},
            coverage_txt=p1_cov,
        )
        with (base_raw / 'd36/sta/nom_tt_025C_1v80/leaves.tsv').open('a') as tf:
            tf.write('# tampered\n')
        with patch.dict(os.environ, {'T052_BASELINE_ROOT': str(froot)}):
            base_tampered = collect(froot, 'BASE')
        check('codexA #2c: tampered leaves.tsv hash mismatch fails marker_hash_errors',
              base_tampered['metrics']['marker_hash_errors'] >= 1 and
              read(rep_dir / 'BASE/verdict.json')['status'] == 'FAIL')

        # 4d. D1: deprecated {*u_macro*} selector without '/' in commands.tcl must trigger coverage_missing + error
        _populate_sta_dir(
            base_raw / 'd36/sta/nom_tt_025C_1v80', def_fix, sinks,
            unannotated_pins=['conb_p1/HI'], exempt_map={'conb_p1/HI': 'constant-driver'},
            coverage_txt=p1_cov, cmd_txt='report_checks -through [get_pins {*u_macro*}]\n',
        )
        with patch.dict(os.environ, {'T052_BASELINE_ROOT': str(froot)}):
            base_bad_d1 = collect(froot, 'BASE')
        check('D1 deprecated {*u_macro*} in commands.tcl caught and blocks PASS',
              base_bad_d1['metrics']['coverage_missing'] >= 1 and
              read(rep_dir / 'BASE/verdict.json')['status'] == 'CANNOT-VERIFY')

        # Restore clean BASE before candidate/D5 fixtures
        _populate_sta_dir(
            base_raw / 'd36/sta/nom_tt_025C_1v80', def_fix, sinks,
            unannotated_pins=['conb_p1/HI', 'g_cpu_sram.u_cpu_ram.g_bank[0].u_macro/dout1[0]'],
            exempt_map={'conb_p1/HI': 'constant-driver',
                        'g_cpu_sram.u_cpu_ram.g_bank[0].u_macro/dout1[0]': 'unconnected-dummy-output'},
            coverage_txt=p1_cov, cmd_txt='report_checks -through [get_pins {*u_macro/*}]\n',
        )
        with patch.dict(os.environ, {'T052_BASELINE_ROOT': str(froot)}):
            collect(froot, 'BASE')

        # Helper to build QS/QU/QC and G40 raw directories
        def setup_sample(phase, cap_max=0.145, macro_cap=0.0125, macro_lim=0.027559999999999998,
                         skew_base=2.8, lat_base=2.8, new_v_clean=True):
            write_lifecycle(phase)
            s_raw = froot / O / 'runs' / ('soc-T052-' + phase)
            write(s_raw / 'observations.json', {
                'phase': phase, 'complete': 'T052_COMPLETE', 'source_hashes': {},
                'comparisons': {k: [{'subject': 'x', 'expected': 1, 'observed': 1}] for k in (
                    'flow_id_errors', 'inherited_metrics_used', 'parent_errors', 'placement_errors',
                    'pg_errors', 'topology_errors', 'equivalence_errors', 'waypoint_audit_errors',
                )},
            })
            (s_raw / '1-openroad-resizertimingpostgrt').mkdir(parents=True, exist_ok=True)
            (s_raw / '1-openroad-resizertimingpostgrt/openroad-resizertimingpostgrt.log').write_text(
                '[INFO GRT-0096] Final congestion report:\nTotal 10 10 10.0% 0 / 0 / 0\n'
            )
            for slug, key in [('openroad-checkantennas-1', 'antenna__violating__nets'),
                              ('soc-repairantennaspostdrt', 'route__drc_errors'),
                              ('odb-reportdisconnectedpins', 'design__disconnected_pin__count')]:
                write(s_raw / ('2-' + slug) / 'or_metrics_out.json', {key: 0})
            write(s_raw / '2-odb-reportdisconnectedpins/or_metrics_out.json',
                  {'design__disconnected_pin__count': 0, 'design__critical_disconnected_pin__count': 0})
            for c in CORNERS:
                _populate_sta_dir(
                    s_raw / 'sta' / c, def_fix, sinks,
                    latency_base=lat_base,
                    coverage_txt=p1_cov,
                    checks_violations=() if new_v_clean else [('cap', 'extra_bad/X', 0.20, 0.25, -0.05)],
                )
            # Adjust second sink latency to test skew_delta
            if skew_base != 2.8:
                with (s_raw / 'sta/nom_ss_100C_1v60/leaves.tsv').open('w') as f:
                    f.write('pin\tedge\tclock\tlatency_ns\n')
                    for idx, pin in enumerate(sinks):
                        lat = lat_base + (0.0 if idx == 0 else skew_base)
                        for edge in ('rise', 'fall'):
                            f.write(f'{pin}\t{edge}\tclk\t{lat:.6f}\n')
                w_path = s_raw / 'sta/nom_ss_100C_1v60/worker.json'
                w_doc = read(w_path)
                w_doc['source_hashes'][str(s_raw / 'sta/nom_ss_100C_1v60/leaves.tsv')] = sha(s_raw / 'sta/nom_ss_100C_1v60/leaves.tsv')
                write(w_path, w_doc)
            segs = [{'net': 'seg1', 'wire_pf': cap_max - 0.01, 'pin_diode_pf': [0.01], 'wire_um': 450.0,
                     'loads': ['_u1_/A'], 'slew_ss_ns': [0.45], 'liberty_limit_pf': 0.20, 'macro_stub': False}]
            if phase == 'QS':
                segs.append({'net': SAMPLES['QS'], 'wire_pf': macro_cap - 0.002, 'pin_diode_pf': [0.002],
                             'wire_um': 18.0, 'loads': ['T052_buf_0/A'], 'slew_ss_ns': [0.35],
                             'liberty_limit_pf': macro_lim, 'macro_stub': True})
            write(s_raw / 'segments.json', {'roots': [SAMPLES[phase]], 'inserted_buffers': ['T052_buf_0'],
                                            'required_nets': [s['net'] for s in segs], 'segments': segs})
            with patch.dict(os.environ, {'T052_BASELINE_ROOT': str(froot)}):
                return collect(froot, phase)

        # 5. Requirement 3 threshold checks: QS 0.0125 + IEEE float 0.027559999999999998 PASS, QU 0.145 PASS vs 0.165 FAIL, QC skew_delta +0.18 PASS vs +0.26 FAIL
        qs_res = setup_sample('QS', cap_max=0.145, macro_cap=0.0125, macro_lim=0.027559999999999998)
        check('Req3 QS passes 0.0125 pF & IEEE float 0.02756 tolerance',
              read(rep_dir / 'QS/verdict.json')['status'] == 'PASS')
        qu_pass = setup_sample('QU', cap_max=0.145)
        check('Req3 QU passes 0.145 <= 0.16 pF', read(rep_dir / 'QU/verdict.json')['status'] == 'PASS')
        qc_pass = setup_sample('QC', cap_max=0.145, lat_base=6.96, skew_base=0.19)
        check('Req3 QC passes nom_ss latency 7.15 <= 7.5 & skew_delta +0.18 <= +0.25',
              read(rep_dir / 'QC/verdict.json')['status'] == 'PASS')

        # Adversarial Req3 FAIL checks (on QC, then restore QC PASS)
        setup_sample('QC', cap_max=0.165, lat_base=7.55, skew_base=0.27)
        v_qc_fail = read(rep_dir / 'QC/verdict.json')
        failed_metrics = {x['metric'] for x in v_qc_fail['reasons']['numeric_failures']}
        check('Req3 rejects 0.165 pF cap, 7.55 ns latency, and +0.26 ns skew_delta',
              v_qc_fail['status'] == 'FAIL' and
              {'segment_cap_max_pf', 'nom_ss_leaf_latency_max_ns', 'skew_delta_max_ns'} <= failed_metrics)
        # Restore QC PASS
        setup_sample('QC', cap_max=0.145, lat_base=6.90, skew_base=0.10)

        # 6. Build G40 fixture and test D5 (missing sample => UNKNOWN/blocked, all 3 PASS with 12 macro residual => PASS, extra => FAIL)
        def setup_g40(narrow_macro_count=12, over_span_long=0, remove_qs=False):
            if remove_qs and (rep_dir / 'QS/verdict.json').is_file():
                (rep_dir / 'QS/verdict.json').unlink()
            write_lifecycle('G40')
            g40_raw = froot / O / 'runs/soc-T052-G40'
            write(g40_raw / 'observations.json', {
                'phase': 'G40', 'complete': 'T052_COMPLETE', 'source_hashes': {},
                'comparisons': {k: [{'subject': 'x', 'expected': 1, 'observed': 1}] for k in (
                    'flow_id_errors', 'inherited_metrics_used', 'parent_errors', 'placement_errors',
                    'pg_errors', 'topology_errors', 'equivalence_errors', 'waypoint_audit_errors',
                )},
            })
            (g40_raw / '1-openroad-resizertimingpostgrt').mkdir(parents=True, exist_ok=True)
            (g40_raw / '1-openroad-resizertimingpostgrt/openroad-resizertimingpostgrt.log').write_text(
                '[INFO GRT-0096] Final congestion report:\nTotal 10 10 10.0% 0 / 0 / 0\n'
            )
            for c in ['nom_' + p for p in PVT]:
                _populate_sta_dir(g40_raw / 'sta' / c, def_fix, sinks, latency_base=6.80, coverage_txt=p1_cov)
            # Build G40 insertion.json + post-39 audit worker.json
            ins_bufs, mapping = [], []
            term_nets, insts_map = {}, {}
            narrow_left = narrow_macro_count
            long_left = over_span_long
            for idx, r in enumerate(manifest_real['nets']):
                anchor = r['net']
                grp = r['group']
                drv_pin = r['driver']['pin']
                leaves = {lp: anchor for lp in r['functional_leaves']}
                mapping.append({'anchor': anchor, 'group': grp, 'branch': anchor, 'sinks': leaves, 'mapped_nets': [anchor]})
                term_nets[drv_pin] = anchor
                if grp in ('macro_output', 'data_long', 'clock'):
                    bname = f'T052_buf_{idx}'
                    out_net = bname + '_out'
                    if grp == 'macro_output' and narrow_left > 0:
                        stub_x = 128000
                        narrow_left -= 1
                    elif grp == 'data_long' and long_left > 0:
                        stub_x = 900000
                        long_left -= 1
                    else:
                        stub_x = 105000
                    site = {'x': stub_x, 'y': 100000, 'orient': 'R0', 'bbox': [stub_x, 100000, stub_x + 1840, 102720]}
                    loads = [x['pin'] for x in r['functional_loads']][:12]
                    for lp in loads:
                        term_nets[lp] = out_net
                    term_nets[bname + '/A'] = anchor
                    term_nets[bname + '/X'] = out_net
                    master = 'sky130_fd_sc_hd__' + ('buf_2' if grp == 'macro_output' else 'clkbuf_8')
                    insts_map[bname] = [master, [site['x'], site['y']], site['orient'], 'FIRM']
                    ins_bufs.append({'instance': bname, 'master': master, 'site': site,
                                     'input_net': anchor, 'output_net': out_net, 'loads': loads})
            write(g40_raw / '40-soc-insertchannelwaypoints/insertion.json', {
                'mapping': mapping, 'buffers': ins_bufs, 'swaps': [],
            })
            write(g40_raw / 'audits/openroad-resizertimingpostgrt/worker.json', {
                'instances': insts_map, 'terminal_nets': term_nets, 'complete': 'T052_COMPLETE',
            })
            with patch.dict(os.environ, {'T052_BASELINE_ROOT': str(froot)}):
                return collect(froot, 'G40')

        # 6a. G40 with 12 narrow-channel macro stubs (>25um -> 12 conservative cap residual) + 19 uncalibrated data_short (54 slew)
        g40_ok = setup_g40(narrow_macro_count=12, over_span_long=0, remove_qs=False)
        m_ok = read(rep_dir / 'model-324.json')
        check('D5 calibrated QS/QU/QC + 12 narrow macro + 54 uncalibrated data_short => 54S/12C PASS',
              g40_ok['metrics']['residual_upper_slew'] == 54 and
              g40_ok['metrics']['residual_upper_cap'] == 12 and
              g40_ok['metrics']['model_unknown'] == 0 and
              m_ok['full1_eligible'] is True and
              read(rep_dir / 'G40/verdict.json')['status'] == 'PASS')

        # 6b. Excess data_long envelope violations (15 roots > 680 um => > 60 slew) => FAIL H9 and blocks full1
        g40_over = setup_g40(narrow_macro_count=12, over_span_long=15, remove_qs=False)
        m_over = read(rep_dir / 'model-324.json')
        v_over = read(rep_dir / 'G40/verdict.json')
        check('D5 over-budget residual_upper_slew > 60 fails H9 and blocks full1',
              g40_over['metrics']['residual_upper_slew'] > 60 and
              m_over['full1_eligible'] is False and
              v_over['status'] == 'FAIL' and v_over['gates']['H9']['status'] == 'FAIL')

        # 6c. Missing QS calibration => macro_output 51 roots UNKNOWN => CANNOT-VERIFY and blocks full1
        g40_miss_qs = setup_g40(narrow_macro_count=0, over_span_long=0, remove_qs=True)
        v_miss_qs = read(rep_dir / 'G40/verdict.json')
        m_miss_qs = read(rep_dir / 'model-324.json')
        check('D5 missing QS forces model_unknown==51, CANNOT-VERIFY on H7/H9, blocks full1',
              g40_miss_qs['metrics']['model_unknown'] == 51 and
              g40_miss_qs['metrics']['residual_upper_slew'] is None and
              m_miss_qs['full1_eligible'] is False and
              v_miss_qs['status'] == 'CANNOT-VERIFY' and
              v_miss_qs['gates']['H7']['status'] == 'CANNOT-VERIFY' and
              v_miss_qs['gates']['H9']['status'] == 'CANNOT-VERIFY')

        # 6d. Test unknown recount fix (T051-RASOAT.md:98): 2 missing metrics => unknown==2 (not 3) and failed contains unknown
        bad_metrics = copy.deepcopy(g40_ok['metrics'])
        bad_metrics['setup_min_ns'] = None
        bad_metrics['hold_min_ns'] = None
        bad_metrics['unknown'] = None
        fin_bad = finish(froot, 'G40', bad_metrics, g40_ok['sources'])
        v_bad = read(rep_dir / 'G40/verdict.json')
        check('finish() exact unknown recount (2 missing => verdict.unknown==2, status==CANNOT-VERIFY)',
              v_bad['unknown'] == 2 and fin_bad['metrics']['unknown'] == 2 and
              v_bad['status'] == 'CANNOT-VERIFY' and
              any(x['metric'] == 'unknown' and x['actual'] == 2 for x in v_bad['reasons']['numeric_failures']))

    return {'status': 'PASS', 'tests_passed': len(tests_run), 'tests': tests_run}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=Path(__file__).resolve().parents[3])
    parser.add_argument('--phase', choices=['B0', 'dry', 'BASE', 'C600', 'QS', 'QU', 'QC', 'G40'])
    parser.add_argument('--verify-readonly', action='store_true', help='Verify real T042-d/PDK inputs and D1/D2/D3 rules offline')
    parser.add_argument('--self-test', action='store_true', help='Run isolated fixture tests for D1-D5, codexA, and Hop2 gates')
    args = parser.parse_args()
    root = args.root.resolve()
    if args.self_test:
        print(json.dumps(self_test(root), ensure_ascii=False, indent=2))
        return
    if args.verify_readonly:
        print(json.dumps(verify_readonly(root), ensure_ascii=False, indent=2))
        return
    require(args.phase is not None, 'Specify --phase, --verify-readonly, or --self-test')
    if args.phase == 'B0':
        require(
            not (root / R / 'hashes.json').exists() and
            not (root / R / 'B0/runner-seal.json').exists() and
            not any((root / R).rglob('started.json')),
            'B0 evidence is already sealed or a tag started',
        )
        try:
            b0(root)
        except (ValueError, OSError, KeyError, TypeError, IndexError) as exc:
            metrics = {key: None for key in read(root / R / 'gates.json')['metrics']['B0']}
            finish(root, 'B0', metrics, {O + '/measure_t052.py': sha(Path(__file__))},
                   {'errors': [type(exc).__name__ + ': ' + str(exc)]})
            raise
    else:
        collect(root, args.phase)


if __name__ == '__main__':
    main()
