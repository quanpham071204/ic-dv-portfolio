"""I6B frozen contracts and parsers. Importing this module has no side effects."""
from __future__ import annotations

from collections import defaultdict
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re

from fix4_i4b_common import (HOME, IMAGE, CORNERS, read, write, sha, require,
                            verify_files, views, number, snapshot)
from fix4_i5b_common import tree_files, verify_tree, output_seal, CONTROL_SHA, FINAL
from measure_t052 import norm

SCRATCH = HOME / 't052-fix4-I6B-scratch'
PRIOR = HOME / 't052-fix4-I4B-scratch'
I5 = HOME / 't052-fix4-I5B-scratch'
RULES = HOME / 't052-fix4-rules-v3.md'
RULES_SHA = '6ce8d95c6fc7a4449052dcb33e8d2764dba7d1abde625456208ee5c4c3b35c47'
BASE_HEAD = '2632e6c71a25597347301c6e55af84f1f915edda'
SOURCE_COMMIT = 'edf00dff99f6c40d67a30c0e22a8191c5d2ed9d6'
SS = CORNERS[1]
NAMES = ('B600', 'B560', 'C')
POLICY = {'level': 'GRT', 'method': 'read_sealed_SS_guides_then_check_antennas',
          'reroute': False, 'incremental_reroute': False, 'repair': False,
          'exports_ODB': False, 'full_chip_check_only': True,
          'report_clean_nets': True, 'post_DRT': False}
PG_PINS = {'VPWR', 'VPB', 'VGND', 'VNB', 'vccd1', 'vssd1'}


def utc():
    return datetime.now(timezone.utc).isoformat()


def digest_object(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':'),
                                    ensure_ascii=False, allow_nan=False).encode()).hexdigest()


def registration_guard(path, expected, *, container=False, execution=False):
    path = Path(path)
    require(sha(path) == expected == path.with_suffix('.sha256').read_text().split()[0],
            'I6B pre-spec SHA mismatch')
    doc = read(path)
    rules = Path('/rules/rules-v3.md') if container else RULES
    require(doc['rules_sha256'] == RULES_SHA == sha(rules), 'Frozen v3 rules changed')
    require(doc['policy'] == POLICY and doc['additional_variants'] == [], 'Unregistered protocol/variant')
    require(doc['base_head'] == BASE_HEAD and set(doc['measurements']) == set(NAMES), 'Wrong I6B registration')
    if execution:
        require(doc['registration_mode'] == 'execution', 'Preview cannot authorize measurement')
    verify_files(doc['files'], container=container)
    if not container:
        verify_files(doc['host_only_files'])
    return doc


def signal_terms(audit):
    result = {}
    for pin, net in audit['terminal_nets'].items():
        if pin.rsplit('/', 1)[-1] not in PG_PINS and net:
            key = norm(pin)
            require(key not in result, 'Ambiguous normalized terminal: ' + key)
            result[key] = norm(net)
    return result


def derive_eco_nets(insertion, control_audit, candidate_audit):
    """Cover connectivity changes AND input-capacitance changes of swapped cells.

    The mapping proves root lineage. The journal and terminal delta prove the
    actual touched nets; unmodified mapped nets are not added by association.
    """
    mapping = insertion['mapping']
    require(len(mapping) == 320 and len({r['anchor'] for r in mapping}) == 320,
            'Expected 320 unique mapped data roots')
    buffers = insertion['buffers']
    outputs = {norm(r['output_net']) for r in buffers}
    require(buffers and len(outputs) == len(buffers), 'Missing/duplicate buffer output')
    before, after = signal_terms(control_audit), signal_terms(candidate_audit)
    c_nets, a_nets = set(before.values()), set(after.values())
    require(a_nets - c_nets == outputs and not c_nets - a_nets,
            'Created/deleted nets disagree with insertion')
    why = defaultdict(set)
    def add(net, reason):
        net = norm(net)
        require(net in a_nets, 'ECO net absent in final audit: ' + net)
        why[net].add(reason)
    for row in buffers:
        add(row['output_net'], 'buffer_output:' + row['instance'])
        add(row['input_net'], 'buffer_input:' + row['instance'])
        for pin, net in row['load_nets'].items():
            require(after.get(norm(pin)) == norm(net), 'Insertion/audit load mismatch: ' + pin)
    all_pins = set(before) | set(after)
    by_instance = defaultdict(set)
    for pin in all_pins:
        by_instance[pin.rsplit('/', 1)[0]].add(pin)
        if before.get(pin) != after.get(pin):
            for value in (before.get(pin), after.get(pin)):
                if value:
                    add(value, 'terminal_change:' + pin)
    for row in insertion['swaps']:
        pins = by_instance[norm(row['instance'])]
        require(pins, 'Swap has no signal terminals')
        for pin in pins:
            for value in (before.get(pin), after.get(pin)):
                if value:
                    add(value, 'swap_master_or_input_cap:' + pin)
    journal = insertion['eco_journal']
    inserted = [r for r in journal if r['op'] == 'insert_buffer']
    require(len(inserted) == len(buffers) and {r['instance'] for r in inserted} ==
            {r['instance'] for r in buffers}, 'Incomplete insertion journal')
    roots = {norm(r['branch']) for r in mapping}
    for row in inserted:
        require(norm(row['input_net']) in roots | outputs, 'Journal loses mapped root lineage')
        for field in ('input_net', 'output_net'):
            add(row[field], 'journal_' + field + ':' + row['instance'])
    return {'nets': sorted(why), 'reasons': {n: sorted(why[n]) for n in sorted(why)},
            'buffer_outputs': sorted(outputs), 'background_nets': sorted(set(why) - outputs),
            'mapping_roots': sorted(roots), 'mapping_sha256': digest_object(mapping),
            'journal_sha256': digest_object(journal)}


def parse_geometry(path, *, segments=False):
    """Strict guide/segment parser; preserve escaped names and reject aliasing."""
    result, current, rows = {}, None, None
    for line in Path(path).read_text().splitlines():
        line = line.strip()
        if not line:
            continue
        if line == '(':
            require(current is not None and rows is None, 'Unexpected geometry open')
            rows = []
        elif line == ')':
            require(current is not None and rows, 'Empty/unterminated geometry')
            key = norm(current)
            require(key not in result, 'Duplicate/aliased geometry net: ' + key)
            result[key] = {'raw_name': current, 'rows': sorted(rows)}
            current, rows = None, None
        elif rows is None:
            require(current is None and len(line.split()) == 1, 'Malformed geometry net name')
            current = line
        else:
            parts = line.split()
            require(len(parts) == (6 if segments else 5), 'Malformed geometry row')
            indexes = (0, 1, 3, 4) if segments else (0, 1, 2, 3)
            require(all(re.fullmatch(r'-?\d+', parts[i]) for i in indexes), 'Invalid geometry coordinate')
            rows.append(line)
    require(current is None and rows is None and result, 'Incomplete/empty geometry file')
    return result


def parse_antenna_report(path):
    """An absent or empty section is UNKNOWN, never a clean antenna result.

    Use OpenROAD's (VIOLATED) bit, computed before two-decimal formatting.
    Rounded displayed ratios are evidence of coverage, not verdict thresholds.
    """
    text = Path(path).read_text()
    sections = re.split(r'(?m)^Net:\s+(\S+)\s*$', text)
    require(len(sections) > 1, 'No antenna net sections')
    result = {}
    for i in range(1, len(sections), 2):
        raw, body = sections[i:i + 2]
        net = norm(raw)
        require(net not in result, 'Duplicate/aliased antenna net: ' + net)
        pairs = re.findall(r'(?m)^\s*(?:Partial|Cumulative) area ratio:\s*(\S+)\s*\n'
                           r'\s*Required ratio:\s*(\S+)([^\n]*)', body)
        # Inspect numeric fields, including unpaired fields in truncated reports.
        # Net/pin/master/layer names may legally contain "nan", "inf" or "info".
        fields = re.findall(r'(?m)^[ \t]*([^:\n]*\b(?:ratio|area)):[ \t]*(\S+)', body)
        for label, token in fields:
            require(number(float(token), 'antenna ' + label.strip() + ': ' + net) >= 0,
                    'Negative antenna ratio/area: ' + net)
        ratio_lines = re.findall(r'(?m)^\s*(?:Partial|Cumulative) area ratio:', body)
        required_lines = re.findall(r'(?m)^\s*Required ratio:', body)
        covered = bool(pairs and len(pairs) == len(ratio_lines) == len(required_lines) and
                       re.search(r'(?m)^\s*Pin:', body) and re.search(r'(?m)^\s*Layer:', body))
        # The engine flag belongs to a Required ratio row, never an identifier.
        violated = any(re.search(r'(?:^|\s)\(VIOLATED\)(?:\s|$)', pair[2]) for pair in pairs)
        result[net] = {'violated': violated if covered else None,
                       'ratio_pair_count': len(pairs), 'raw_name': raw,
                       'section_sha256': hashlib.sha256(body.encode()).hexdigest()}
    return result


def measurements_for_targets(targets, report, geometry, existing):
    require(targets == sorted(set(targets)) and targets, 'Empty/duplicate/unordered target list')
    rows = {}
    for net in targets:
        row = report.get(net)
        value = row['violated'] if row and net in geometry and net in existing else None
        rows[net] = value
    return rows
