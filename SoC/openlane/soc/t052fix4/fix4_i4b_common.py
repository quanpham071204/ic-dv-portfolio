"""Pure Python contracts shared by the H-B host and container workers."""
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path

HOME = Path('/home/quanpham071204')
SCRATCH = HOME / 't052-fix4-I4B-scratch'
IMAGE = 'ghcr.io/efabless/openlane2:2.3.10@sha256:37c3bd4ea0534a276cb2deb88d601044857bad2807b9bc5b36efe9d02c62624e'
K1_SHA = '0cff41485d37324cca70381ed45ef0fd465877869bbb13ab3abf716c7dd6de33'
CORNERS = ('nom_tt_025C_1v80', 'nom_ss_100C_1v60', 'nom_ff_n40C_1v95')
VIEWS = {'odb': '.odb', 'def': '.def', 'nl': '.nl.v', 'pnl': '.pnl.v', 'sdc': '.sdc'}
STEPS = ('Odb.DiodesOnPorts', 'OpenROAD.RepairAntennas', 'OpenROAD.ResizerTimingPostGRT')


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sha(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b''):
            h.update(chunk)
    return h.hexdigest()


def read(path):
    def pairs(items):
        result = {}
        for key, value in items:
            require(key not in result, f'Duplicate JSON key: {key}')
            result[key] = value
        return result
    return json.loads(Path(path).read_text(), object_pairs_hook=pairs,
                      parse_constant=lambda value: (_ for _ in ()).throw(ValueError(value)))


def write(path, doc):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + '.tmp')
    tmp.write_text(json.dumps(doc, indent=2, ensure_ascii=False, allow_nan=False) + '\n')
    tmp.replace(path)


def number(value, label):
    require(isinstance(value, (int, float)) and not isinstance(value, bool)
            and math.isfinite(value), f'Missing/nonfinite measurement: {label}')
    return value


def guarded_spec(path, expected):
    path = Path(path)
    require(len(expected) == 64 and sha(path) == expected, 'Pre-spec SHA mismatch')
    require(path.with_suffix('.sha256').read_text().split()[0] == expected,
            'Pre-spec sidecar mismatch')
    doc = read(path)
    require(doc['l70_post_insert_allowlist'] == [], 'H-B requires an empty L70 allowlist')
    return doc


def verify_files(rows, *, container=False):
    for row in rows:
        path = Path(row['container' if container else 'host'])
        require(path.is_file() and sha(path) == row['sha256'], f'Input hash mismatch: {path}')


def views(directory):
    return {key: str(Path(directory) / ('soc_top' + suffix)) for key, suffix in VIEWS.items()}


def snapshot(block):
    """Use real ODB methods; mocks exercise this same function in self-tests."""
    return {inst.getName(): [inst.getMaster().getName(), list(inst.getLocation()),
                            str(inst.getOrient()), str(inst.getPlacementStatus()),
                            bool(inst.isDoNotTouch())]
            for inst in block.getInsts()}


def validate_mapping(before, after, count=320):
    """Diodes may be added; root/driver/functional-sink topology may not change."""
    require(len(before) == len(after) == count, 'Missing/duplicate data roots')
    def index(rows):
        result = {row['anchor']: row for row in rows}
        require(len(result) == count, 'Duplicate data root anchor')
        require(len({row['branch'] for row in rows}) == count, 'Duplicate live branch')
        return result
    left, right = index(before), index(after)
    require(set(left) == set(right), 'Data root set changed')
    fields = ('anchor', 'group', 'branch', 'branch_driver', 'manifest_driver', 'sinks',
              'mapped_nets', 'resolution', 'inferred')
    for anchor in sorted(left):
        for field in fields:
            require(field in left[anchor] and field in right[anchor]
                    and left[anchor][field] == right[anchor][field],
                    f'Data root topology changed: {anchor}/{field}')


def verify_seal(directory, parent_sha):
    directory = Path(directory)
    seal = read(directory / 'seal.json')
    require(sha(directory / 'seal.json') == (directory / 'seal.sha256').read_text().split()[0],
            'K1_39 seal SHA mismatch')
    require(seal['parent_pre_spec_sha256'] == parent_sha, 'K1_39 parent pre-spec mismatch')
    actual_files = {str(p.relative_to(directory)) for p in directory.rglob('*') if p.is_file()}
    require(actual_files == set(seal['files']) | {'seal.json', 'seal.sha256'},
            'K1_39 sealed file set changed')
    for rel, expected in seal['files'].items():
        require(sha(directory / rel) == expected, f'K1_39 frozen hash mismatch: {rel}')
    return seal


def control_parent_sha(spec, parent_sha):
    origin = spec.get('reused_control')
    return origin['parent_pre_spec_sha256'] if origin else parent_sha


def verify_control_seal(directory, spec, parent_sha):
    """Verify original bytes without rewriting an old control's provenance."""
    seal = verify_seal(directory, control_parent_sha(spec, parent_sha))
    origin = spec.get('reused_control')
    if origin:
        require(sha(Path(directory) / 'seal.json') == origin['seal_sha256'], 'Reused control seal drift')
        require(seal['files']['frozen/soc_top.odb'] == origin['odb_sha256'], 'Reused control ODB drift')
    return seal


def antenna_count(state):
    value = number(state['metrics'].get('route__antenna_violation__count'), 'antenna count')
    require(value >= 0 and int(value) == value, 'Invalid antenna count')
    return int(value)


def compose_verdict(original, corresponding_clock, corresponding_grt, history_ok,
                    insertion_ok, antenna, data_converged, macro_ok):
    """The historical L70 gate is never replaced by the later insertion boundary."""
    # Validate unconditionally: an earlier FAIL must not hide a missing measurement.
    for key in ('part_a_pass_code_formula', 'part_a_pass_gates918_formula', 'part_b_l70_pass'):
        require(isinstance(original[key], bool), f'Unknown I4 verdict: {key}')
    require(all(isinstance(value, bool) for value in
                (history_ok, insertion_ok, data_converged, macro_ok)), 'Unknown L70/convergence/macro gate')
    antenna = number(antenna, 'antenna')
    corresponding_grt = number(corresponding_grt, 'K1_39 new GRT violations')
    corresponding_clock = number(corresponding_clock, 'K1_39 outside clock delta')
    common = (history_ok and insertion_ok and antenna == 0
              and data_converged is True and macro_ok is True
              and corresponding_grt == 0 and corresponding_clock <= 0.03)
    return {formula: bool(common and original['part_a_pass_' + formula]
                          and original['part_b_l70_pass'])
            for formula in ('code_formula', 'gates918_formula')}
