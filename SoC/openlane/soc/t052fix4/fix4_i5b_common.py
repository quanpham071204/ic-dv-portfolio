"""Frozen I5B contracts; all host writes belong to the new scratch."""
from __future__ import annotations
from pathlib import Path
from fix4_i4b_common import (HOME, IMAGE, CORNERS, read, write, sha, require, number,
                             views, verify_files, verify_seal)

SCRATCH = HOME / 't052-fix4-I5B-scratch'
PRIOR = HOME / 't052-fix4-I4B-scratch'
RULES = HOME / 't052-fix4-rules-v2.md'
RULES_SHA = 'efb08d2c8a96bb2eff708e975efc41c05d60a5ca988549e2d5be23499abcc06d'
CONTROL_SHA = '13bb788457980ec6b315f0fc7890f35e09915cdec15218f51fed420ba0eed129'
BASE_HEAD = 'fb1823bcb8b28100d3990c082472f0fdc9c75bcb'
DIODE = 'sky130_fd_sc_hd__diode_2'
FINAL = '40-soc-insertchannelwaypoints'
VARIANTS = ('B600-AR', 'B560-AR')
POLICY = {'method': 'explicit_eco_net_diodes', 'master': DIODE,
          'target': 'previously_measured_violating_T052_buf_outputs',
          'passes': 1, 'diodes_per_functional_sink': 4, 'max_diodes': 1024,
          'site_radius_um': 40, 'max_pin_manhattan_um': 40,
          'macro_halo_um': 20, 'move_existing_cells': False,
          'dpl': False, 'native_repair_antennas': False}


def tree_files(root):
    root = Path(root)
    result = {}
    for p in sorted(root.rglob('*')):
        require(not p.is_symlink(), 'Symlink in sealed tree: ' + str(p))
        if p.is_file():
            result[str(p.relative_to(root))] = sha(p)
    return result


def verify_tree(root, files):
    require(tree_files(root) == files, 'Sealed tree changed: ' + str(root))


def registration_guard(path, expected, *, container=False, execution=False):
    path = Path(path)
    require(sha(path) == expected == path.with_suffix('.sha256').read_text().split()[0],
            'I5B pre-spec SHA mismatch')
    doc = read(path)
    require(doc['rules_sha256'] == RULES_SHA, 'Frozen rules SHA missing or changed')
    rules = Path('/rules/rules-v2.md') if container else RULES
    require(sha(rules) == RULES_SHA, 'Frozen rules bytes changed')
    require(doc['repair_policy'] == POLICY and tuple(doc['variants']) == VARIANTS,
            'Repair registration changed')
    if execution:
        require(doc['registration_mode'] == 'execution', 'Preview cannot authorize EDA')
    verify_files(doc['files'], container=container)
    if not container:
        verify_files(doc['host_only_files'])
    return doc


def output_seal(root, parent, *, create=False):
    root = Path(root)
    path = root / 'output-seal.json'
    files = {k: v for k, v in tree_files(root).items() if k != path.name}
    if create:
        require(not path.exists(), 'Output already sealed')
        write(path, {'parent_pre_spec_sha256': parent, 'files': files})
    else:
        require(read(path) == {'parent_pre_spec_sha256': parent, 'files': files},
                'Output seal mismatch: ' + str(root))
