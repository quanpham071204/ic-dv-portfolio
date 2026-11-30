#!/usr/bin/env python3
"""Fail-closed production guard tests; no Docker, OpenROAD, or old-tree writes."""
from __future__ import annotations
import argparse
import builtins
import copy
from pathlib import Path
import symtable
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
import fix4_i7b_common as c
import evaluate_fix4_i7b as e
import run_fix4_i7b as runner
import antenna_meter_i7b as meter
import repair_eco_i7b as are


def proxy_fixture():
    """Each getNet call returns a distinct SWIG-like proxy for one database net."""
    class NetProxy:
        def __init__(self, name):
            self.name = name
        def getName(self):
            return self.name
        def isSpecial(self):
            return False
        def getSigType(self):
            return 'SIGNAL'
        def isDoNotTouch(self):
            return False
        def setDoNotTouch(self, value):
            pass
    class Terminal:
        def __init__(self, name, net=None):
            self.name, self.net, self.wrong_pg = name, net, False
        def getName(self):
            return self.name
        def getIoType(self):
            return 'INPUT'
        def getSigType(self):
            return 'POWER' if self.name in ('VPWR', 'VPB') else 'GROUND' if self.name in ('VGND', 'VNB') else 'SIGNAL'
        def getMTerm(self):
            return self
        def getNet(self):
            return NetProxy('wrong' if self.wrong_pg else self.net) if self.net else None
        def connect(self, net):
            self.net = net.getName()
    gate = Terminal('A', 'T052_buf_119_out')
    gate.getInst = lambda: SimpleNamespace(getMaster=lambda: SimpleNamespace(isBlock=lambda: False))
    terms = {n: Terminal(n) for n in ('DIODE', 'VPWR', 'VPB', 'VGND', 'VNB')}
    master = SimpleNamespace(getMTerms=lambda: list(terms.values()))
    site = {'x': 0, 'y': 0, 'orient': 'R0', 'bbox': [0, 0, 10, 10]}
    inst = SimpleNamespace(setOrient=lambda v: None, setLocation=lambda x, y: None,
        setPlacementStatus=lambda v: None, getBBox=lambda: site['bbox'],
        getName=lambda: 'T052_ARE_diode_1', findITerm=terms.get)
    updates, creations = [], []
    def create(*args):
        creations.append(args)
        return inst
    event = {'op': 'insert_diode', 'master': c.DIODE, 'producer': 'registered_eco_repair_i7b',
        'instance': 'T052_ARE_diode_1', 'net': 'T052_buf_119_out', 'sink': 'wire5099/A', 'site': site}
    plan = {'repair_nets': [event['net']], 'gate_anchors': {event['net']: [event['sink']]}}
    net = NetProxy(event['net'])
    return SimpleNamespace(event=event, plan=plan, gate=gate, inst=inst, terms=terms,
        creations=creations, updates=updates, net=net,
        odb=SimpleNamespace(dbInst=SimpleNamespace(create=create)),
        db=SimpleNamespace(findMaster=lambda name: master),
        block=SimpleNamespace(findInst=lambda name: None, findNet=lambda name: NetProxy(name)),
        index=SimpleNamespace(select_site_exact=lambda *a, **kw: site, units=1000,
            update_inst=lambda *args: updates.append(args)))


def insert_proxy_fixture(f):
    with patch.dict(sys.modules, {'odb': f.odb}), patch.object(are, 'point', return_value=[0, 0]), \
            patch.object(are, 'bbox', side_effect=lambda box: box):
        return are.insert_diode(f.db, f.block, f.event, f.plan, f.index,
                               {f.event['net']: f.net}, {f.event['sink']: f.gate})


def diode_fixture():
    plan = {'repair_nets': ['background'], 'gate_anchors': {'background': ['sink/A']},
            'per_net_diodes': {'background': 4}, 'expected_diodes': 4}
    rows = [{'op': 'insert_diode', 'master': c.DIODE, 'producer': 'registered_eco_repair_i7b',
        'instance': 'T052_ARE_diode_' + str(i), 'net': 'background', 'sink': 'sink/A',
        'pin_manhattan_um': i, 'site': {'x': i, 'y': 0, 'orient': 'R0'}} for i in range(1, 5)]
    return plan, rows


def meter_fixture(root):
    root.mkdir(parents=True, exist_ok=True)
    text = 'eco\n(\n0 0 met1 100 0 met1\n)\n'
    for n in ('before.segments', 'after.segments'):
        (root / n).write_text(text)
    (root / 'antenna-all.rpt').write_text('Net: eco\n  Pin: sink/A (cell)\n    Layer: met1\n'
        '      Partial area ratio: 2.00\n      Required ratio: 400.00 (Side area)\n')
    parsed = c.parse_antenna_report(root / 'antenna-all.rpt')
    c.write(root / 'report-sections.json', parsed)
    c.write(root / 'route-invariance.json', {'all_routes_equal': True, 'temporary_wires_removed': True,
        'all_routes_sha256': c.digest_object(c.parse_geometry(root / 'before.segments', segments=True))})
    m = {'complete': True, 'meter': c.METER, 'measured_utc': '2026-11-30T00:00:02+00:00',
        'target_nets': ['eco'], 'targets_sha256': c.digest_object(['eco']), 'values': {'eco': False},
        'live_net_names': ['eco'], 'all_violating_nets': [], 'missing_nets': [],
        'violating_nets': [], 'background_violating_nets': [],
        'artifacts': {n: c.sha(root / n) for n in c.METER['required_artifacts']}}
    c.write(root / 'measurement.json', m)
    return m


def control_fixture(root):
    root.mkdir(parents=True, exist_ok=True)
    source = root.parent / 'source'
    source.mkdir()
    for p in c.views(source).values():
        Path(p).write_text('sealed')
    src_audit = {'instances': {'sink': ['cell', [0, 0], 'R0', 'PLACED']},
                 'terminal_nets': {'sink/A': 'eco'}}
    c.write(source / 'audit.json', src_audit)
    native = 'eco\n(\n0 0 met1 100 0 met1\n)\n'
    (source / 'native.segments').write_text(native)
    source_plan = {'host_audit': str(source / 'audit.json'), 'views_sha256': {k: c.sha(p) for k, p in c.views(source).items()},
        'guide_sha256': 'guide', 'host_native_segments': str(source / 'native.segments')}
    c.write(root / 'audits/openroad-resizertimingpostgrt/worker.json', src_audit)
    c.write(root / 'job_done.json', {'complete': True, 'name': 'C', 'i7b_parent_sha256': 'parent',
                                   'finished_utc': '2026-11-30T00:00:03+00:00'})
    c.write(root / 'started.json', {'utc': '2026-11-30T00:00:01+00:00', 'parent_pre_spec_sha256': 'parent'})
    for corner in c.CORNERS:
        dest = root / 'sta' / corner
        dest.mkdir(parents=True)
        (dest / 'source.segments').write_text(native)
        (dest / 'routed.segments').write_text(native)
        (dest / 'commands.tcl').write_text('global_route -start_incremental\n'
            'global_route -end_incremental -allow_congestion -guide_file fresh.guide -verbose\n')
        (dest / 'empty-report.log').write_text('[INFO GRT-0096] Final congestion report:\nTotal 100 90 90.00% 0 / 0 / 0\n')
        c.write(dest / 'session-proof.json', {'allowed_dirty_nets': [], 'changed_routes': [], 'diodes': [],
            'empty_reporting_evidence': {'method': 'fresh_parent_no_dirty_API_no_DB_operations_between_callbacks',
                'native_reroute_messages': 0, 'full_chip_congestion_report': True,
                'log_sha256': c.sha(dest / 'empty-report.log')},
            'native_incremental_dirty_nets': [], 'routing_protocol': c.POLICY['routing'],
            'source_views_sha256': source_plan['views_sha256'], 'source_guide_sha256': 'guide',
            'cells_before': {'sink': ['cell', [0, 0], 'R0', 'PLACED', False]},
            'cells_after': {'sink': ['cell', [0, 0], 'R0', 'PLACED', False]},
            'existing_cells_unchanged': True, 'existing_terminals_unchanged': True,
            'functional_partition_unchanged': True})
    meter_fixture(root / 'antenna')
    (root / 'antenna/commands.tcl').write_text('read_guides fresh.guide\ncheck_antennas -verbose\n')
    for k, p in c.views(root / 'frozen').items():
        Path(p).parent.mkdir(exist_ok=True)
        Path(p).write_text('sealed')
    return {'sources': {'C': source_plan}, 'control_targets': ['eco'], 'plan': {'repair_nets': []},
            'frozen_utc': '2026-11-30T00:00:00+00:00'}


class ARETests(unittest.TestCase):
    def test_real_first_event_distinct_proxies_complete_insertion_and_pg(self):
        f = proxy_fixture()
        self.assertIsNot(f.gate.getNet(), f.net)
        self.assertNotEqual(f.gate.getNet(), f.net)
        self.assertIs(insert_proxy_fixture(f), f.inst)
        self.assertEqual(len(f.creations), 1)
        self.assertEqual(len(f.updates), 1)
        self.assertEqual(f.event['pin_manhattan_um'], 0)
        for pin, net in [('DIODE', f.event['net']), ('VPWR', 'VPWR'), ('VPB', 'VPWR'),
                         ('VGND', 'VGND'), ('VNB', 'VGND')]:
            self.assertEqual(f.terms[pin].getNet().getName(), net)

    def test_original_proxy_identity_bug_reproduced_before_cell_creation(self):
        f = proxy_fixture()
        with patch.object(are, 'same_net', side_effect=lambda a, b: a == b):
            with self.assertRaisesRegex(ValueError, r"anchor='wire5099/A'.*same_net"):
                insert_proxy_fixture(f)
        self.assertEqual(f.creations, [])

    def test_anchor_failures_name_anchor_and_exact_failed_predicate(self):
        for predicate in ('exists', 'same_net', 'input', 'non_clock', 'non_block'):
            f = proxy_fixture()
            if predicate == 'exists':
                f.gate = None
            elif predicate == 'same_net':
                f.gate.net = 'other'
            elif predicate == 'input':
                f.gate.getIoType = lambda: 'OUTPUT'
            elif predicate == 'non_clock':
                f.gate.name = 'CLK'
            else:
                f.gate.getInst = lambda: SimpleNamespace(getMaster=lambda: SimpleNamespace(isBlock=lambda: True))
            with self.subTest(predicate=predicate), self.assertRaisesRegex(ValueError,
                    r"anchor='wire5099/A'.*" + predicate):
                insert_proxy_fixture(f)
            self.assertEqual(f.creations, [])

    def test_disconnected_anchor_still_rejected(self):
        f = proxy_fixture()
        f.gate.net = None
        with self.assertRaisesRegex(ValueError, r'wire5099/A.*same_net'):
            insert_proxy_fixture(f)

    def test_wrong_pg_net_still_rejected_with_anchor_and_supply(self):
        for pin in ('VPWR', 'VPB', 'VGND', 'VNB'):
            f = proxy_fixture()
            f.terms[pin].wrong_pg = True
            with self.subTest(pin=pin), self.assertRaisesRegex(ValueError, 'wire5099/A.*supply=' + pin):
                insert_proxy_fixture(f)

    def test_exact_baseline_cells_positive(self):
        c.exact_old_cells({'x': ['m', [0, 1], 'R0', 'PLACED', False]},
                         {'x': ['m', [0, 1], 'R0', 'PLACED', False], 'new': []})

    def test_any_cell_field_change_or_removal_fails(self):
        before = {'x': ['m', [0, 1], 'R0', 'PLACED', False]}
        for after in ({}, {'x': ['other', [0, 1], 'R0', 'PLACED', False]},
                      {'x': ['m', [460, 1], 'R0', 'PLACED', False]},
                      {'x': ['m', [0, 1], 'MX', 'PLACED', False]},
                      {'x': ['m', [0, 1], 'R0', 'FIRM', False]},
                      {'x': ['m', [0, 1], 'R0', 'PLACED', True]}):
            with self.subTest(after=after), self.assertRaises(ValueError):
                c.exact_old_cells(before, after)

    def test_full_gate_counts_positive_including_background(self):
        plan, records = diode_fixture()
        c.diode_guard(records, plan)

    def test_diode_outside_net_or_gate_fails(self):
        for field, value in (('net', 'outside'), ('sink', 'other/A')):
            plan, records = diode_fixture()
            records[0][field] = value
            with self.subTest(field=field), self.assertRaises(ValueError):
                c.diode_guard(records, plan)

    def test_missing_excess_duplicate_diode_fails(self):
        plan, rows = diode_fixture()
        for records in (rows[:-1], rows + [rows[0]], [rows[0]] * 4):
            with self.subTest(count=len(records)), self.assertRaises(ValueError):
                c.diode_guard(records, plan)

    def test_wrong_master_producer_or_name_fails(self):
        for field, value in (('master', 'sky130_fd_sc_hd__diode_1'), ('producer', 'OpenROAD.RepairAntennas'),
                              ('instance', 'T052_buf_9')):
            plan, rows = diode_fixture()
            rows[0][field] = value
            with self.subTest(field=field), self.assertRaises(ValueError):
                c.diode_guard(rows, plan)

    def test_distance_nonfinite_or_outside_bound_fails(self):
        for distance in (-1, 40.0000001, float('nan'), float('inf'), None):
            plan, rows = diode_fixture()
            rows[0]['pin_manhattan_um'] = distance
            with self.subTest(distance=distance), self.assertRaises(ValueError):
                c.diode_guard(rows, plan)

    def test_per_gate_or_net_count_change_fails(self):
        plan, rows = diode_fixture()
        plan['per_net_diodes']['background'] = 3
        with self.assertRaises(ValueError):
            c.diode_guard(rows, plan)

    def test_R2_production_accepts_scoped_I7B_background_diodes(self):
        from test_fix4_i5b import clone_control
        control, clone = clone_control()
        candidate = copy.deepcopy(control)
        plan, rows = diode_fixture()
        for r in rows:
            candidate['instances'][r['instance']] = [c.DIODE, [r['site']['x'], 0], 'R0', 'FIRM']
            candidate['terminal_nets'][r['instance'] + '/DIODE'] = r['net']
        result = e.rule_r2_are(control, candidate, clone, [], rows, plan)
        self.assertTrue(result['pass'])
        self.assertEqual(len(result['all_additions']), 4)
        rows[0]['net'] = 'outside'
        with self.assertRaises(ValueError):
            e.rule_r2_are(control, candidate, clone, [], rows, plan)

    def test_no_site_and_replay_site_mismatch_stop_before_inst_creation(self):
        import repair_eco_i7b as repair
        plan, rows = diode_fixture()
        event = rows[0]
        pin = SimpleNamespace(getName=lambda: 'A')
        sink = SimpleNamespace(getNet=lambda: net, getIoType=lambda: 'INPUT', getMTerm=lambda: pin,
                               getInst=lambda: SimpleNamespace(getMaster=lambda: SimpleNamespace(isBlock=lambda: False)))
        signal = SimpleNamespace(getName=lambda: 'DIODE', getIoType=lambda: 'INPUT', getSigType=lambda: 'SIGNAL')
        master = SimpleNamespace(getMTerms=lambda: [signal])
        net = SimpleNamespace(getName=lambda: 'background', isSpecial=lambda: False, getSigType=lambda: 'SIGNAL')
        db = SimpleNamespace(findMaster=lambda name: master)
        block = SimpleNamespace(findInst=lambda name: None)
        for no_site in (True, False):
            def select(*a, **kw):
                if no_site:
                    raise ValueError('No legal site')
                return {**event['site'], 'x': 999}
            index = SimpleNamespace(select_site_exact=select)
            with patch.dict(sys.modules, {'odb': SimpleNamespace()}), patch.object(repair, 'point', return_value=(0, 0)):
                with self.assertRaises(ValueError):
                    repair.insert_diode(db, block, event, plan, index, {'background': net}, {'sink/A': sink})

    def test_route_guard_allows_only_dirty_net(self):
        self.assertEqual(c.route_guard({'eco': [1], 'bg': [1]}, {'eco': [2], 'bg': [1]}, ['eco']), ['eco'])

    def test_unrelated_added_removed_or_changed_route_fails(self):
        for after in ({'eco': [1], 'bg': [2]}, {'eco': [1]}, {'eco': [1], 'bg': [1], 'extra': [0]}):
            with self.subTest(after=after), self.assertRaises(ValueError):
                c.route_guard({'eco': [1], 'bg': [1]}, after, ['eco'])

    def test_control_cannot_change_any_route(self):
        with self.assertRaises(ValueError):
            c.route_guard({'eco': [1]}, {'eco': [2]}, [])

    def test_incremental_command_disables_native_DPL_and_expansion(self):
        c.routing_commands_guard(['global_route -start_incremental',
            'global_route -end_incremental -allow_congestion -guide_file x -verbose'], True)

    def test_full_route_native_repair_DPL_or_unsafe_incremental_fails(self):
        for bad in ('global_route -verbose', 'repair_antennas', 'detailed_placement',
                    'source native.tcl', 'detailed_route', 'global_route -end_incremental -verbose'):
            with self.subTest(command=bad), self.assertRaises(ValueError):
                c.routing_commands_guard(['global_route -start_incremental', bad], True)

    def test_valid_meter_and_missing_geometry_is_null_FAIL(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            meter_fixture(root)
            self.assertFalse(meter.validate(root, ['eco'])['values']['eco'])
            values = c.measurements_for_targets(['eco'], c.parse_antenna_report(root / 'antenna-all.rpt'), {}, {'eco'})
            self.assertIsNone(values['eco'])
            self.assertFalse(e.rule_r4_prime(['eco'], values)['pass'])

    def test_meter_artifact_tamper_fails(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            meter_fixture(root)
            (root / 'antenna-all.rpt').write_text('changed')
            with self.assertRaises(ValueError):
                meter.validate(root, ['eco'])

    def test_meter_route_change_even_after_rehash_fails(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            m = meter_fixture(root)
            (root / 'after.segments').write_text('eco\n(\n0 0 met1 200 0 met1\n)\n')
            m['artifacts']['after.segments'] = c.sha(root / 'after.segments')
            c.write(root / 'measurement.json', m)
            with self.assertRaises(ValueError):
                meter.validate(root, ['eco'])

    def test_meter_target_shrink_or_fake_clean_value_fails(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            m = meter_fixture(root)
            with self.assertRaises(ValueError):
                meter.validate(root, [])
            m['values'] = {'eco': True}
            c.write(root / 'measurement.json', m)
            with self.assertRaises(ValueError):
                meter.validate(root, ['eco'])

    def test_valid_control_full_production_output_validator(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td) / 'C'
            doc = control_fixture(root)
            self.assertTrue(e.validate_output(root, 'C', doc, 'parent')['complete'])

    def test_stale_control_or_wrong_parent_fails(self):
        for change in ('utc', 'parent'):
            with tempfile.TemporaryDirectory() as td:
                root = Path(td) / 'C'
                doc = control_fixture(root)
                p = c.read(root / 'started.json')
                p['utc' if change == 'utc' else 'parent_pre_spec_sha256'] = (
                    '2026-11-29T00:00:00+00:00' if change == 'utc' else 'other')
                c.write(root / 'started.json', p)
                with self.assertRaises(ValueError):
                    e.validate_output(root, 'C', doc, 'parent')

    def test_control_background_move_fails_production_validator(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td) / 'C'
            doc = control_fixture(root)
            p = root / 'audits/openroad-resizertimingpostgrt/worker.json'
            aud = c.read(p)
            aud['instances']['sink'][1][0] = 460
            c.write(p, aud)
            with self.assertRaises(ValueError):
                e.validate_output(root, 'C', doc, 'parent')

    def test_control_unregistered_cell_or_terminal_fails(self):
        for field in ('instances', 'terminal_nets'):
            with tempfile.TemporaryDirectory() as td:
                root = Path(td) / 'C'
                doc = control_fixture(root)
                p = root / 'audits/openroad-resizertimingpostgrt/worker.json'
                aud = c.read(p)
                aud[field]['extra'] = ['cell', [0, 0], 'R0', 'PLACED'] if field == 'instances' else 'eco'
                c.write(p, aud)
                with self.assertRaises(ValueError):
                    e.validate_output(root, 'C', doc, 'parent')

    def test_control_route_change_fails_production_validator(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td) / 'C'
            doc = control_fixture(root)
            (root / 'sta' / c.SS / 'routed.segments').write_text('eco\n(\n0 0 met1 200 0 met1\n)\n')
            with self.assertRaises(ValueError):
                e.validate_output(root, 'C', doc, 'parent')

    def test_meter_must_not_reroute(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td) / 'C'
            doc = control_fixture(root)
            with (root / 'antenna/commands.tcl').open('a') as f:
                f.write('global_route -verbose\n')
            with self.assertRaises(ValueError):
                e.validate_output(root, 'C', doc, 'parent')

    def test_registration_policy_rules_sidecar_inputs_and_preview_guards(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / 'pre_spec.json'
            input_p = Path(td) / 'input'
            input_p.write_text('frozen')
            doc = {'schema': 'T052-fix4-I7B-ARE-v1', 'base_head': c.BASE_HEAD, 'policy': c.POLICY,
                'meter': c.METER, 'names': list(c.NAMES), 'rules_sha256': c.RULES_SHA, 'v2_rules_sha256': c.V2_SHA,
                'registration_mode': 'execution', 'files': [{'host': str(input_p), 'sha256': c.sha(input_p)}],
                'host_only_files': [], 'plan': {}, 'runtime': c.RUNTIME}
            def save(d):
                c.write(p, d)
                digest = c.sha(p)
                p.with_suffix('.sha256').write_text(digest + '  pre_spec.json\n')
                return digest
            with patch.object(c, 'derive_plan', return_value={}):
                digest = save(doc)
                c.registration_guard(p, digest, execution=True)
                for field, value in (('policy', {}), ('meter', {}), ('names', ['C']),
                                      ('runtime', {}), ('rules_sha256', '0' * 64), ('registration_mode', 'dry-run-preview')):
                    bad = {**doc, field: value}
                    digest = save(bad)
                    with self.subTest(field=field), self.assertRaises(ValueError):
                        c.registration_guard(p, digest, execution=True)
                digest = save(doc)
                input_p.write_text('changed')
                with self.assertRaises(ValueError):
                    c.registration_guard(p, digest, execution=True)
                p.with_suffix('.sha256').write_text('0' * 64)
                with self.assertRaises(ValueError):
                    c.registration_guard(p, digest)

    def test_docker_locked_readonly_offline_only_I7B_out_writable(self):
        cmd, out = runner.docker_command('B600-ARE', 'parent', runner.FROZEN)
        self.assertEqual(cmd[:5], ['flock', '-w', str(c.RUNTIME['lock_wait_s']), str(c.HOME / '.openlane.lock'), 'docker'])
        for opt in ('--read-only', '--network=none', '--pull=never'):
            self.assertIn(opt, cmd)
        mounts = [cmd[i + 1] for i, v in enumerate(cmd) if v == '--mount']
        self.assertEqual([x for x in mounts if not x.endswith(',readonly')],
                         ['type=bind,src=' + str(out) + ',dst=/out'])
        self.assertTrue(out.is_relative_to(c.SCRATCH))

    def test_unregistered_variant_fails(self):
        with self.assertRaises(ValueError):
            runner.docker_command('B600-AR', 'parent', runner.FROZEN)

    def test_output_seal_detects_missing_added_or_changed_file(self):
        for action in ('missing', 'added', 'changed'):
            with tempfile.TemporaryDirectory() as td:
                root = Path(td)
                (root / 'x').write_text('x')
                c.output_seal(root, 'parent', create=True)
                if action == 'missing':
                    (root / 'x').unlink()
                else:
                    (root / ('y' if action == 'added' else 'x')).write_text('changed')
                with self.assertRaises(ValueError):
                    c.output_seal(root, 'parent')

    def test_every_post_hash_guard_attempted_on_failure(self):
        with tempfile.TemporaryDirectory() as td:
            seen = []
            def fail(*a, **kw):
                seen.append('inputs')
                raise ValueError('bad hash')
            with patch.object(runner, 'registration_guard', fail), \
                    patch.object(runner, '_verify_all_hashes', lambda *a: seen.append('protected')), \
                    patch.object(runner, 'verify_prior', lambda: seen.append('prior')), \
                    patch.object(runner, 'verify_score', lambda *a: seen.append('score')):
                with self.assertRaises(ValueError):
                    runner.post_hashes('test', Path(td), 'parent', Path(td))
            self.assertEqual(seen, ['inputs', 'protected', 'prior', 'score'])

    def test_unsealed_score_and_pipeline_error_invalidate_verdict(self):
        for errors in ([], ['bad protected hash']):
            with tempfile.TemporaryDirectory() as td:
                root = Path(td)
                c.write(root / 'evaluation/current.json', {'status': 'MEASURED', 'offline_v3_pass': True,
                    'offline_v2_pass': True, 'parent_pre_spec_sha256': 'parent'})
                with patch.object(runner, 'SCRATCH', root):
                    runner.report({}, 'parent', errors)
                r = c.read(root / 'results.json')
                self.assertFalse(r['pipeline_complete_valid'])
                self.assertIsNone(r['results']['B600-ARE']['offline_v3_pass'])

    def test_dry_run_final_hash_failure_returns_nonzero_without_Docker(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            with patch.object(sys, 'argv', ['runner', '--stage', 'all', '--dry-run', '--local-check-dir', str(root)]), \
                    patch.object(runner, 'prepare', return_value=({'files': [], 'host_only_files': []}, 'parent', root)), \
                    patch.object(runner, 'docker_command', return_value=(['not-executed'], root)), \
                    patch.object(runner, 'post_hashes', side_effect=ValueError('final hash')), \
                    patch.object(runner.subprocess, 'run', side_effect=AssertionError('No Docker')):
                self.assertEqual(runner.main(), 1)

    def test_local_override_cannot_authorize_physical_run(self):
        with patch.object(sys, 'argv', ['runner', '--stage', 'all', '--local-check-dir', '/tmp/i7b-no-exec']):
            with self.assertRaises(ValueError):
                runner.main()

    def test_archive_activation_preserves_all_bytes_and_rejects_overwrite_or_tampering(self):
        import archive_fix4_i7b_fix1 as archive
        with tempfile.TemporaryDirectory() as td:
            home = Path(td)
            scratch, dest = home / 'scratch', home / 'attempt-1'
            pre = scratch / 'registration/pre_spec.json'
            c.write(pre, {'plan': {}, 'files': []})
            parent = c.sha(pre)
            pre.with_suffix('.sha256').write_text(parent + '  pre_spec.json\n')
            candidate = scratch / 'outputs/B600-ARE'
            c.write(candidate / 'host_timing.json', {'returncode': 1})
            c.write(candidate / 'started.json', {'parent_pre_spec_sha256': parent})
            (candidate / 'host_stderr.log').write_text('Invalid/clock/non-gate diode anchor\n')
            c.write(candidate / 'mutation/mutation.request.json', {'parent_pre_spec_sha256': parent, 'plan': {}})
            c.write(scratch / 'results.json', {'parent_pre_spec_sha256': parent, 'errors': ['mutation'],
                'pipeline_complete_valid': False, 'results': {'B600-ARE': {'offline_v3_pass': None}}})
            c.write(scratch / 'outputs/C/job_done.json', {'complete': True})
            c.output_seal(scratch / 'outputs/C', parent, create=True)
            (scratch / '.runner.lock').touch()
            log = home / 'soc-teleport-logs/T052-I7B-run1.log'
            log.parent.mkdir()
            log.write_bytes(b'original run1\n')
            before = c.tree_files(scratch)
            with patch.object(archive, 'SCRATCH', scratch), patch.object(archive, 'HOME', home), \
                    patch.object(archive, 'REPO', home / 'repo'), patch.object(archive, 'ATTEMPT1_SHA', parent):
                archive.archive(dest, activate=True)
                self.assertFalse(scratch.exists())
                self.assertEqual(c.tree_files(dest / 'raw'), before)
                self.assertEqual(c.tree_files(dest / 'original-active'), before)
                archive.verify_archive(dest)
                with self.assertRaisesRegex(ValueError, 'already exists'):
                    archive.archive(dest, activate=True)
                (dest / 'original-active/results.json').write_text('tampered')
                with self.assertRaisesRegex(ValueError, 'Relocated attempt'):
                    archive.verify_archive(dest)

    def test_attempt_archive_lineage_change_is_rejected(self):
        import archive_fix4_i7b_fix5 as fifth
        import archive_fix4_i7b_fix4 as fourth
        import archive_fix4_i7b_fix3 as archive
        import archive_fix4_i7b_fix2 as second
        import archive_fix4_i7b_fix1 as first
        parts = {'raw': {'a': 'one'}, 'registered-code': {'b': 'two'}, 'external-log': {'c': 'three'}}
        previous = {'runtime_archive': '/unused',
            'raw_tree_sha256': c.digest_object(parts['raw']),
            'registered_code_tree_sha256': c.digest_object(parts['registered-code']),
            'external_log_tree_sha256': c.digest_object(parts['external-log'])}
        doc = {'previous_attempt': {**previous, 'previous_attempt': {**previous, 'previous_attempt': copy.deepcopy(previous)}}}
        doc['previous_attempt'] = {**previous, 'previous_attempt': doc['previous_attempt']}
        doc['previous_attempt'] = {**previous, 'previous_attempt': doc['previous_attempt']}
        with patch.object(fifth, 'verify_archive', return_value={'files': parts}), \
                patch.object(fourth, 'verify_archive', return_value={'files': parts}), \
                patch.object(archive, 'verify_archive', return_value={'files': parts}), \
                patch.object(second, 'verify_archive', return_value={'files': parts}), \
                patch.object(first, 'verify_archive', return_value={'files': parts}):
            runner.verify_attempt_archive(doc)
            generation = doc['previous_attempt']
            for _ in range(5):
                for key in ('raw_tree_sha256', 'registered_code_tree_sha256', 'external_log_tree_sha256'):
                    original = generation[key]
                    generation[key] = '0' * 64
                    with self.subTest(key=key), self.assertRaisesRegex(ValueError, 'lineage changed'):
                        runner.verify_attempt_archive(doc)
                    generation[key] = original
                generation = generation.get('previous_attempt')

    def test_wrong_attempt_order_cannot_rewrite_old_failure_or_checks(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            scratch, frozen = root / 'scratch', root / 'new-registration'
            c.write(scratch / 'registration/pre_spec.json', {'attempt': 1})
            c.write(scratch / 'results.json', {'status': 'original failure'})
            c.write(frozen / 'pre_spec.json', {'attempt': 2})
            before = c.tree_files(scratch)
            with patch.object(runner, 'SCRATCH', scratch), patch.object(runner, 'FROZEN', frozen):
                for options in (['--stage', 'all'], ['--stage', 'all', '--dry-run'], ['--stage', 'self-test']):
                    with patch.object(sys, 'argv', ['runner', *options]), self.assertRaisesRegex(ValueError,
                            'archive it before any output writes'):
                        runner.main()
                    self.assertEqual(c.tree_files(scratch), before)

    def test_all_module_globals_resolve(self):
        for name in ('repair_eco_i7b', 'container_exec_i7b', 'evaluate_fix4_i7b', 'antenna_meter_i7b', 'probe_i7b', 'segments_i7b',
                     'router_api_i7b', 'runtime_i7b', 'archive_fix4_i7b_fix4', 'run_fix4_i7b'):
            source = (HERE / (name + '.py')).read_text()
            table = symtable.symtable(source, name, 'exec')
            defined = {s.get_name() for s in table.get_symbols() if s.is_assigned() or s.is_imported() or s.is_namespace()}
            refs = set()
            def visit(t):
                for s in t.get_symbols():
                    if s.is_referenced() and s.is_global():
                        refs.add(s.get_name())
                for child in t.get_children():
                    visit(child)
            visit(table)
            self.assertEqual(refs - defined - set(dir(builtins)) - {'__file__', '__name__'}, set(), name)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output', type=Path, required=True)
    args = p.parse_args()
    root = args.output.resolve()
    c.require(root.is_relative_to(Path('/tmp')) or root.is_relative_to(c.SCRATCH) or root.is_relative_to(runner.REPO),
              'Test output escapes allowed roots')
    temp_root = root / 'checks/tmp'
    temp_root.mkdir(parents=True, exist_ok=True)
    tempfile.tempdir = str(temp_root)
    suites = [('I7B', unittest.defaultTestLoader.loadTestsFromTestCase(ARETests))]
    import test_fix4_i7b_fix2 as tests2
    suites += [('I7B-FIX2', unittest.defaultTestLoader.loadTestsFromModule(tests2))]
    import test_fix4_i7b_fix3 as tests3
    suites += [('I7B-FIX3', unittest.defaultTestLoader.loadTestsFromModule(tests3))]
    import test_fix4_i7b_fix4 as tests4
    suites += [('I7B-FIX4', unittest.defaultTestLoader.loadTestsFromModule(tests4))]
    import test_fix4_i7b_fix5 as fix5
    suites += [('I7B-FIX5', unittest.defaultTestLoader.loadTestsFromModule(fix5))]
    import test_fix4_i6b as tests6
    import test_fix4_i5b as tests5
    suites += [('I6B', unittest.defaultTestLoader.loadTestsFromModule(tests6)),
               ('v2', unittest.defaultTestLoader.loadTestsFromModule(tests5))]
    results = {}
    with patch.object(tests6.c, 'SCRATCH', temp_root), patch.object(tests6.runner, 'SCRATCH', temp_root), \
            patch.object(tests5.c, 'SCRATCH', temp_root), patch.object(tests5.runner, 'SCRATCH', temp_root):
        for name, suite in suites:
            result = unittest.TextTestRunner(verbosity=2).run(suite)
            results[name] = {'tests': result.testsRun, 'failures': len(result.failures), 'errors': len(result.errors)}
    c.write(root / 'checks/selftest.json', results)
    return 0 if all(not r['failures'] and not r['errors'] for r in results.values()) else 1


if __name__ == '__main__':
    raise SystemExit(main())
