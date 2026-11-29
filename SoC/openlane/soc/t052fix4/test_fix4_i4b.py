#!/usr/bin/env python3
"""Pure Python production-contract tests; no Docker, OpenROAD or OpenLane needed."""
from __future__ import annotations

import copy
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import types
import unittest
from unittest.mock import Mock, patch

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
import fix4_i4b_common as c
import run_fix4_i4b as host
from evaluate_fix4_i4b import additions, boundary, verify_antenna_measurement


def mapping():
    return [{'anchor': f'r{n}', 'branch': f'n{n}', 'group': 'data_long',
             'branch_driver': f'd{n}/X', 'manifest_driver': f'd{n}/X',
             'sinks': {f's{n}/A': f'n{n}'}, 'mapped_nets': [f'n{n}'],
             'resolution': 'direct_driver', 'inferred': False} for n in range(320)]


class Contracts(unittest.TestCase):
    def test_grt_antenna_tcl_routes_then_checks_in_one_interpreter(self):
        # Exercise the shipped Tcl with the actual OpenLane common/grt.tcl.
        # Only EDA commands and io/layer setup are stubbed; no EDA is launched.
        import ctypes
        import ctypes.util
        library = ctypes.util.find_library('tcl8.6')
        if not library:
            self.skipTest('Tcl 8.6 library unavailable')
        lib = ctypes.CDLL(library)
        lib.Tcl_CreateInterp.restype = ctypes.c_void_p
        lib.Tcl_Eval.argtypes = [ctypes.c_void_p, ctypes.c_char_p]
        lib.Tcl_GetStringResult.argtypes = [ctypes.c_void_p]
        lib.Tcl_GetStringResult.restype = ctypes.c_char_p
        lib.Tcl_DeleteInterp.argtypes = [ctypes.c_void_p]
        interp = lib.Tcl_CreateInterp()
        preamble = r'''
set calls {}
set env(SCRIPTS_DIR) /stub
set env(STEP_DIR) /auxiliary
set env(_ANTENNA_REPORT) /auxiliary/reports/antenna.rpt
set env(GRT_MACRO_EXTENSION) 0
set env(GRT_OVERFLOW_ITERS) 50
set env(GRT_ALLOW_CONGESTION) 0
rename source real_source
proc source {path} {
    if {[string match */common/grt.tcl $path]} {
        uplevel #0 [list real_source $::grt_source]
    } elseif {![string match */common/* $path]} {error "Unexpected source $path"}
}
proc read_current_odb {} {lappend ::calls read}
proc all_clocks {} {return clk}
proc set_propagated_clock {clks} {lappend ::calls propagate}
proc set_macro_extension {extension} {}
proc global_route {args} {set ::routed 1; lappend ::calls global_route}
proc write_guide {path} {lappend ::calls guide}
proc check_antennas {args} {
    if {![info exists ::routed]} {error {ANT-0008}}
    lappend ::calls check_antennas
}
proc write_views {} {error {Auxiliary check must not export views}}
rename puts real_puts
proc puts {args} {}
'''
        ref = c.HOME / 't052-fix4-I4-ref/scripts/openroad/common/grt.tcl'
        self.assertTrue(ref.is_file())
        script = preamble + '\nset grt_source {' + str(ref) + '}\n'
        script += (HERE / 'check_grt_antennas_i4b.tcl').read_text() + '\njoin $calls ,'
        try:
            rc = lib.Tcl_Eval(interp, script.encode())
            result = lib.Tcl_GetStringResult(interp).decode()
            self.assertEqual(rc, 0, result)
            self.assertEqual(result, 'read,propagate,global_route,guide,check_antennas')
        finally:
            lib.Tcl_DeleteInterp(interp)

    def test_auxiliary_antenna_step_preserves_views_and_standard_parser_contract(self):
        import container_exec_i4b as worker
        with tempfile.TemporaryDirectory(dir=host.SCRATCH / 'checks') as temp:
            root = Path(temp)
            state = c.views(root / 'inserted')
            for name in state.values():
                c.write(name, {'fixture': 'view'})
            c.write(root / 'state.json', {**state, 'metrics': {}})
            mutation = [None]
            test = self

            class Base:
                config_vars = ['GRT_OVERFLOW_ITERS']

                @classmethod
                def get_all_config_variables(cls):
                    return [types.SimpleNamespace(name=n) for n in ('PDK_ROOT', 'GRT_OVERFLOW_ITERS')]

                @classmethod
                def load(cls, config_path, state_path, *, pdk_root):
                    test.assertEqual(cls.outputs, [])
                    test.assertEqual(cls.config_vars, Base.config_vars)
                    test.assertEqual(c.read(config_path), {'PDK_ROOT': '/pdk', 'GRT_OVERFLOW_ITERS': 50})
                    test.assertTrue(Path(cls().get_script_path()).is_file())
                    return cls()

                def start(instance, *, step_dir):
                    dest = Path(step_dir)
                    after = {**state, 'metrics': {'route__antenna_violation__count': 7}, 'spef': None}
                    if mutation[0] == 'state':
                        after['odb'] = '/unexpected.odb'
                    if mutation[0] == 'input':
                        Path(state['odb']).write_text('overwritten')
                    if mutation[0] == 'export':
                        c.write(dest / 'soc_top.odb', {})
                    if mutation[0] == 'metric':
                        after['metrics'] = {}
                    c.write(dest / 'state_out.json', after)
                    for rel in ('after_grt.guide', 'reports/antenna.rpt', 'reports/antenna_summary.rpt'):
                        c.write(dest / rel, {'fixture': 'report'})

            module = types.ModuleType('openlane.steps.openroad')
            module.CheckAntennas = module.GlobalRouting = Base
            cfg = {'PDK_ROOT': '/pdk', 'GRT_OVERFLOW_ITERS': 50, 'UNRELATED': 42}
            with patch.dict(sys.modules, {'openlane.steps.openroad': module}), \
                    patch.object(worker, 'step_config', return_value=cfg), patch.object(worker, 'guard'):
                measured = worker.measure_grt_antennas(root / 'state.json', root / 'antenna')
                self.assertEqual(measured['antenna_count'], 7)
                self.assertFalse(measured['used_for_sta_clock'])
                for bad in ('state', 'export', 'metric', 'input'):
                    mutation[0] = bad
                    with self.subTest(bad=bad), self.assertRaises((ValueError, KeyError)):
                        worker.measure_grt_antennas(root / 'state.json', root / bad)

    def test_antenna_evidence_rejects_route_or_source_substitution(self):
        with tempfile.TemporaryDirectory(dir=host.SCRATCH / 'checks') as temp:
            root = Path(temp)
            final = '40-soc-insertchannelwaypoints'
            for path in c.views(root / final).values():
                c.write(path, {})
            measured = {'level': 'GRT', 'routing': 'full_chip_auxiliary', 'step_id': 'T052.CheckGRTAntennas',
                'antenna_count': 0, 'input_views_unchanged': True, 'exports_design_views': False,
                'used_for_sta_clock': False, 'replaces_post_DRT_check': False,
                'source_view_sha256': {k: c.sha(p) for k, p in c.views(root / final).items()}, 'artifacts': {}}
            for rel in ('after_grt.guide', 'reports/antenna.rpt', 'reports/antenna_summary.rpt'):
                c.write(root / 'check-antennas' / rel, {})
                measured['artifacts'][rel] = c.sha(root / 'check-antennas' / rel)
            c.write(root / 'check-antennas/state_out.json', {'metrics': {'route__antenna_violation__count': 0}})
            job = {'final_views_dir': final, 'antenna_count': 0, 'antenna_measurement': measured,
                   'sta_clock_routing': 'K1_39_incremental_eco_replay'}
            c.write(root / 'check-antennas/measurement.json', measured)
            verify_antenna_measurement(root, job)
            for key, value in (('used_for_sta_clock', True), ('replaces_post_DRT_check', True),
                               ('exports_design_views', True), ('level', 'DRT'), ('antenna_count', 1)):
                bad = {**measured, key: value}
                c.write(root / 'check-antennas/measurement.json', bad)
                with self.subTest(key=key), self.assertRaises(ValueError):
                    verify_antenna_measurement(root, {**job, 'antenna_measurement': bad})
            c.write(root / 'check-antennas/measurement.json', measured)
            (root / final / 'soc_top.odb').write_text('changed')
            with self.assertRaisesRegex(ValueError, 'different design views'):
                verify_antenna_measurement(root, job)

    def test_incremental_sta_all_corners_emit_evaluator_artifacts(self):
        """Run the production replay/report writer with mocked OpenDB and Tcl."""
        import insert_fix4_i4b as worker
        import clock_clone_worker as clock
        from evaluate_fix4_i import STA_RPTS
        with tempfile.TemporaryDirectory(dir=host.SCRATCH / 'checks') as temp:
            root = Path(temp)
            state = c.views(root / 'inserted')
            for path in state.values():
                c.write(path, {'fixture': 'view'})
            clone = root / 'clone.json'
            c.write(clone, {'cells': [], 'parent_nets': []})
            opts = {'variant_id': 'B600', 'clock_clone_spec_path': str(clone)}
            spec = {'variants': {'B600': opts}, 'k1_base': {
                'soc_top_odb_sha256': c.sha(state['odb']), 'clock_clone_spec_sha256': c.sha(clone)}}
            c.write(root / 'pre_spec.json', spec)
            digest = c.sha(root / 'pre_spec.json')
            (root / 'pre_spec.sha256').write_text(digest)
            c.write(root / 'insertion.json', {'eco_journal': [{'stage': 'pass1', 'op': 'swap',
                'instance': 'sink', 'after': 'buf2', 'site': {'x': 1, 'y': 2, 'orient': 'R0'}}],
                'final_raw_partition': {'fixture': 'partition'}})
            c.write(root / 'audit.json', {'instances': {'sink': ['buf2', [1, 2], 'R0', 'FIRM']}})
            c.write(root / 'nom.tlef', {})
            cfg = {'TECH_LEFS': {'nom': str(root / 'nom.tlef')}, 'GRT_OVERFLOW_ITERS': 50}

            def load(*args):
                inst = Mock()
                inst.getName.return_value = 'sink'
                inst.getMaster().getName.return_value = 'buf2'
                inst.getLocation.return_value = (1, 2)
                inst.getOrient.return_value = 'R0'
                inst.getPlacementStatus.return_value = 'FIRM'
                term = Mock()
                term.getIoType.return_value = 'INPUT'
                term.getMTerm().getName.return_value = 'CLK'
                term.getNet.return_value = None
                inst.getITerms.return_value = [term]
                block = Mock()
                block.getInsts.return_value = [inst]
                block.findInst.return_value = inst
                block.getNets.return_value = []
                block.getDbUnitsPerMicron.return_value = 1000
                design = Mock(getBlock=Mock(return_value=block))
                return Mock(), design

            commands = []
            def tcl(design, command, out):
                commands.append(command)
                match = re.search(r' > \{([^}]+)\}$', command)
                if match:
                    Path(match[1]).write_text('Startpoint: fixture\n')
                match = re.search(r'-guide_file \{([^}]+)\}', command)
                if match:
                    Path(match[1]).write_text('fixture guide\n')
                match = re.search(r'set f \[open \{([^}]+)\} w\]', command)
                if match:
                    Path(match[1]).write_text('pin\tedge\tclock\tlatency_ns\nsink/CLK\trise\tclk\t1\n')
                return ''

            with patch.object(worker, 'load_design', side_effect=load), \
                    patch.object(worker, 'configure_grt'), patch.object(worker, 'terminal_index', return_value={}), \
                    patch.object(worker, 'partition_digest', return_value={'fixture': 'partition'}), \
                    patch.object(worker, 'signal_partition'), patch.object(worker, 'tcl', side_effect=tcl), \
                    patch.object(worker, 'annotation_context', side_effect=lambda d, p: c.write(p / 'annotation-context.json', {})), \
                    patch.object(worker, 'segment_observations', side_effect=lambda d, r, p: c.write(p / 'segments.json', {})), \
                    patch.object(clock, '_measure_nets_ss', return_value=([], {})), \
                    patch.object(worker, 'grt_guide_wire_um', return_value={}), \
                    patch.dict(os.environ, {'I4B_WORKER_SHA256': digest}):
                for corner in c.CORNERS:
                    output = root / 'sta' / corner
                    request = {'fix4_options': opts, 'expected_pre_spec_sha256': digest,
                        'pre_spec_path': str(root / 'pre_spec.json'),
                        'pre_spec_sha_path': str(root / 'pre_spec.sha256'), 'pre_spec_env_key': 'I4B_WORKER_SHA256',
                        'k1_state': state, 'state': state, 'views': state, 'config': cfg, 'phase': 'G40',
                        'corner': corner, 'insertion_path': str(root / 'insertion.json'),
                        'audit_path': str(root / 'audit.json'), 'output': str(output),
                        'clk_seg_dir': str(root / 'clock_segments_ss')}
                    worker.sta_incremental_worker(request)
                    observed = c.read(output / 'worker.json')
                    self.assertEqual(observed['parasitics'], 'GRT_INCREMENTAL')
                    self.assertEqual(observed['clock_sink_universe'], ['sink/CLK'])
                    for name in STA_RPTS:
                        self.assertEqual((output / (name + '.rpt')).read_text().count('T052_COMPLETE'), 1)
                    for path, digest_value in observed['source_hashes'].items():
                        self.assertEqual(c.sha(path), digest_value)
                    if corner == c.CORNERS[1]:
                        self.assertIn(str(output / 'segments.json'), observed['source_hashes'])
                        self.assertTrue((root / 'clock_segments_ss/clock_segments.json').is_file())
            self.assertEqual(sum(cmd == 'global_route -start_incremental' for cmd in commands), 3)
            self.assertEqual(sum(cmd.startswith('global_route -end_incremental') for cmd in commands), 3)
            self.assertFalse(any('check_antennas' in cmd or 'write_db' in cmd for cmd in commands))

    def test_functional_groups_keep_all_diodes_without_diode_only_branches(self):
        import insert_fix4_i4b as worker
        def term(name, master, xy):
            return types.SimpleNamespace(getInst=lambda: types.SimpleNamespace(
                getName=lambda: name, getMaster=lambda: types.SimpleNamespace(getName=lambda: master)),
                getMTerm=lambda: types.SimpleNamespace(getName=lambda: 'DIODE' if '__diode_' in master else 'A'),
                xy=xy)
        gates = [term('left', 'sky130_fd_sc_hd__buf_2', (0, 0)),
                 term('right', 'sky130_fd_sc_hd__buf_2', (10000000, 0))]
        diodes = [term('ANTENNA_' + str(n), 'sky130_fd_sc_hd__diode_2',
                       (n * 100, 0) if n < 15 else (10000000 - n * 100, 0)) for n in range(30)]
        with patch.object(worker, '_term_anchor_point', side_effect=lambda t: t.xy):
            groups = worker.functional_load_groups(gates + diodes, [], 1000)
            self.assertEqual(len(groups), 2)
            self.assertEqual(sorted(id(t) for g in groups for t in g), sorted(id(t) for t in gates + diodes))
            self.assertTrue(all(sum(t in gates for t in g) == 1 for g in groups))
            self.assertEqual(set(id(t) for t in groups[0][1:]), set(id(t) for t in diodes[:15]))
            self.assertEqual(worker.functional_load_groups(gates + diodes, [], 1000, single=True), [gates + diodes])
            with self.assertRaisesRegex(ValueError, 'no functional loads'):
                worker.functional_load_groups(diodes, [], 1000)
            with self.assertRaisesRegex(ValueError, 'Duplicate'):
                worker.functional_load_groups(gates + [gates[0]], [], 1000)

    def test_functional_grouping_retains_old_partition_without_diodes(self):
        import insert_fix4_i4b as worker
        gates = [Mock() for _ in range(25)]
        for n, gate in enumerate(gates):
            gate.getInst().getName.return_value = 'gate' + str(n)
            gate.getInst().getMaster().getName.return_value = 'sky130_fd_sc_hd__buf_2'
            gate.getMTerm().getName.return_value = 'A'
        with patch.object(worker, '_term_anchor_point', side_effect=lambda t: (gates.index(t), 0)):
            groups = worker.functional_load_groups(gates, [], 1000)
        self.assertEqual([len(g) for g in groups], [12, 6, 7])
        self.assertEqual([t for g in groups for t in g], gates)

    def test_reused_control_keeps_original_parent_and_rejects_wrong_sha(self):
        with tempfile.TemporaryDirectory(dir=host.SCRATCH / 'checks') as temp:
            root = Path(temp)
            c.write(root / 'frozen/soc_top.odb', {'mock': 'ODB'})
            files = {'frozen/soc_top.odb': c.sha(root / 'frozen/soc_top.odb')}
            c.write(root / 'seal.json', {'parent_pre_spec_sha256': 'a' * 64, 'files': files})
            (root / 'seal.sha256').write_text(c.sha(root / 'seal.json'))
            spec = {'reused_control': {'parent_pre_spec_sha256': 'a' * 64,
                     'seal_sha256': c.sha(root / 'seal.json'), 'odb_sha256': files['frozen/soc_top.odb']}}
            with self.assertRaises(ValueError):
                c.verify_seal(root, 'b' * 64)
            c.verify_control_seal(root, spec, 'b' * 64)
            spec['reused_control']['odb_sha256'] = 'f' * 64
            with self.assertRaisesRegex(ValueError, 'ODB drift'):
                c.verify_control_seal(root, spec, 'b' * 64)
            spec['reused_control']['seal_sha256'] = 'f' * 64
            with self.assertRaisesRegex(ValueError, 'seal drift'):
                c.verify_control_seal(root, spec, 'b' * 64)

    def test_dispatch_uses_i4b_worker(self):
        import container_exec_i4b as container
        import insert_fix4_i4b as worker
        with patch.object(container, 'guard'), patch.object(container, 'derived_guard'), \
                patch.object(worker, 'mutate_i4') as mutate:
            container.odb_dispatch('insert', {'test': 'request'})
            mutate.assert_called_once_with({'test': 'request'})

    def test_reuse_completed_control_never_launches_docker(self):
        with tempfile.TemporaryDirectory(dir=host.SCRATCH / 'checks') as temp:
            root = Path(temp)
            c.write(root / 'output/job_done.json', {'complete': True})
            host.output_seal(root / 'output', 'a' * 64, create=True)
            doc = {'reused_control': {'parent_pre_spec_sha256': 'a' * 64}}
            with patch.object(host, 'verify_host_inputs'), patch.object(host, 'guarded_spec'), \
                    patch.object(host, 'docker_command', return_value=(['docker'], root / 'output')), \
                    patch.object(host.subprocess, 'run') as run:
                host.run_container('k1-39', doc, 'b' * 64, root)
                run.assert_not_called()

    def test_new_archive_flags_refuse_dry_run_and_partial_stage(self):
        for flag, value in (('--archive-candidate-failure', 'reason'), ('--reuse-control-from', 'attempt-2')):
            for args in (['--dry-run'], ['--stage', 'b600']):
                with patch.object(sys, 'argv', ['run_fix4_i4b.py', flag, value, *args]), \
                        patch.object(host, 'archive_candidate_failure') as archive, \
                        patch.object(host, 'reuse_control_from_attempt') as reuse, \
                        self.assertRaises(SystemExit):
                    host.main()
                archive.assert_not_called()
                reuse.assert_not_called()

    def test_archive_candidate_failure_preserves_and_reuses_control(self):
        with tempfile.TemporaryDirectory(dir=host.SCRATCH / 'checks') as temp:
            root = Path(temp)
            spec = {'registration_mode': 'execution', 'l70_post_insert_allowlist': [], 'files': [],
                    'variants': {'B600': {'target': 600}, 'B560': {'target': 560}},
                    'k1_39_derivation': {'source_odb_sha256': c.K1_SHA}}
            c.write(root / 'registration/pre_spec.json', spec)
            digest = c.sha(root / 'registration/pre_spec.json')
            (root / 'registration/pre_spec.sha256').write_text(digest)
            c.write(root / 'outputs/K1_39/job_done.json', {'complete': True,
                    'parent_pre_spec_sha256': digest, 'executed_steps': [{'id': x} for x in c.STEPS]})
            host.output_seal(root / 'outputs/K1_39', digest, create=True)
            c.write(root / 'inputs/k1_39/frozen/soc_top.odb', {'mock': 'control'})
            files = {'frozen/soc_top.odb': c.sha(root / 'inputs/k1_39/frozen/soc_top.odb')}
            c.write(root / 'inputs/k1_39/seal.json', {'parent_pre_spec_sha256': digest, 'files': files})
            (root / 'inputs/k1_39/seal.sha256').write_text(c.sha(root / 'inputs/k1_39/seal.json'))
            results = {'parent_pre_spec_sha256': digest, 'pipeline_complete_valid': False, 'results': {}}
            for variant in ('B600', 'B560'):
                dest = root / 'outputs' / variant
                c.write(dest / 'host_timing.json', {'returncode': 1})
                c.write(dest / 'host_command.json', {'parent_pre_spec_sha256': digest})
                (dest / 'host_stderr.log').write_text('Incomplete target net T052_buf_145_out: drvs=1 flds=0')
                results['results'][variant] = {'status': 'ERROR', 'offline_screen_pass': None}
            c.write(root / 'results.json', results)
            with patch.object(host, 'SCRATCH', root), patch.object(host, 'REG', root / 'registration'), \
                    patch.object(host, 'INPUTS', root / 'inputs'):
                c.write(root / 'outputs/B600/job_done.json', {'unexpected': True})
                with self.assertRaisesRegex(ValueError, 'completed candidate'):
                    host.archive_candidate_failure('Test candidate failure')
                (root / 'outputs/B600/job_done.json').unlink()
                host.archive_candidate_failure('Test candidate failure')
                archive = root / 'attempts/attempt-2'
                before = c.sha(archive / 'inputs/k1_39/seal.json')
                host.reuse_control_from_attempt('attempt-2')
                self.assertEqual(c.sha(root / 'inputs/k1_39/seal.json'), before)
                self.assertEqual(len(host.prior_attempts()), 1)
                self.assertFalse((root / 'outputs/B600').exists())
                with self.assertRaises(ValueError):
                    host.reuse_control_from_attempt('attempt-2')

    def test_normalized_root_lookup_keeps_escapes_and_fails_closed(self):
        import container_exec_i4b as worker

        def net(name, special=False, signal='SIGNAL'):
            return Mock(getName=Mock(return_value=name), isSpecial=Mock(return_value=special),
                        getSigType=Mock(return_value=signal))

        raw = net(r'g_cpu_sram.u_cpu_ram.dout\[0\]\[11\]')
        branch = 'g_cpu_sram.u_cpu_ram.dout[0][11]'
        # Anchor and branch intentionally differ: never substitute anchor/root.
        rows = [{'anchor': 'historical-root', 'branch': branch}]
        block = Mock(getNets=Mock(return_value=[raw, net('VPWR', signal='POWER')]))
        self.assertEqual(worker.mapped_root_nets(block, rows), [raw])
        block.findNet.assert_not_called()
        for nets, message in (([raw, net(branch)], 'Ambiguous normalized'),
                              ([], 'historical-root'),
                              ([net(branch, special=True)], 'disappeared'),
                              ([net(branch, signal='GROUND')], 'disappeared')):
            block.getNets.return_value = nets
            with self.subTest(message=message), self.assertRaisesRegex(ValueError, message):
                worker.mapped_root_nets(block, rows)

    def test_archive_antenna_failure_keeps_insertions_and_nested_control_parent(self):
        with tempfile.TemporaryDirectory(dir=host.SCRATCH / 'checks') as temp:
            root = Path(temp)
            origin_sha = 'a' * 64
            c.write(root / 'inputs/k1_39/frozen/soc_top.odb', {'fixture': 'control'})
            files = {'frozen/soc_top.odb': c.sha(root / 'inputs/k1_39/frozen/soc_top.odb')}
            c.write(root / 'inputs/k1_39/seal.json', {'parent_pre_spec_sha256': origin_sha, 'files': files})
            (root / 'inputs/k1_39/seal.sha256').write_text(c.sha(root / 'inputs/k1_39/seal.json'))
            spec = {'registration_mode': 'execution', 'l70_post_insert_allowlist': [], 'files': [],
                    'variants': {'B600': {'target': 600}, 'B560': {'target': 560}},
                    'k1_39_derivation': {'source_odb_sha256': c.K1_SHA},
                    'reused_control': {'parent_pre_spec_sha256': origin_sha,
                        'odb_sha256': files['frozen/soc_top.odb'],
                        'seal_sha256': c.sha(root / 'inputs/k1_39/seal.json')}}
            c.write(root / 'registration/pre_spec.json', spec)
            digest = c.sha(root / 'registration/pre_spec.json')
            (root / 'registration/pre_spec.sha256').write_text(digest)
            worker = {**spec, 'parent_pre_spec_sha256': digest}
            c.write(root / 'inputs/worker_pre_spec.json', worker)
            worker_sha = c.sha(root / 'inputs/worker_pre_spec.json')
            (root / 'inputs/worker_pre_spec.sha256').write_text(worker_sha)
            c.write(root / 'outputs/K1_39/job_done.json', {'complete': True,
                'parent_pre_spec_sha256': origin_sha, 'executed_steps': [{'id': x} for x in c.STEPS]})
            host.output_seal(root / 'outputs/K1_39', origin_sha, create=True)
            results = {'parent_pre_spec_sha256': digest, 'pipeline_complete_valid': False, 'results': {}}
            for variant in ('B600', 'B560'):
                dest = root / 'outputs' / variant
                c.write(dest / 'host_timing.json', {'returncode': 1})
                c.write(dest / 'host_command.json', {'parent_pre_spec_sha256': digest})
                (dest / 'host_stderr.log').write_text('OpenROAD.CheckAntennas: [ANT-0008]')
                ins_dir = dest / '40-soc-insertchannelwaypoints'
                for path in c.views(ins_dir).values():
                    c.write(path, {'fixture': 'insertion'})
                c.write(ins_dir / 'insertion.json', {'pre_spec_sha256': worker_sha,
                    'fix4_options': spec['variants'][variant], 'complete': 'T052_COMPLETE',
                    'views': c.views('/out/40-soc-insertchannelwaypoints')})
                results['results'][variant] = {'status': 'ERROR', 'offline_screen_pass': None}
            c.write(root / 'results.json', results)
            with patch.object(host, 'SCRATCH', root), patch.object(host, 'REG', root / 'registration'), \
                    patch.object(host, 'INPUTS', root / 'inputs'):
                ins_file = root / 'outputs/B600/40-soc-insertchannelwaypoints/insertion.json'
                original = c.read(ins_file)
                c.write(ins_file, {**original, 'pre_spec_sha256': 'f' * 64})
                with self.assertRaisesRegex(ValueError, 'insertion provenance'):
                    host.archive_candidate_failure('fixture')
                c.write(ins_file, original)
                expected = c.sha(ins_file)
                host.archive_candidate_failure('fixture')
                archive = root / 'attempts/attempt-3'
                self.assertEqual(c.sha(archive / ins_file.relative_to(root)), expected)
                host.reuse_control_from_attempt('attempt-3')
                reused = c.read(root / 'inputs/reused_control.json')
                self.assertEqual(reused['parent_pre_spec_sha256'], origin_sha)
                self.assertEqual(reused['archive_pre_spec_sha256'], digest)
                c.verify_control_seal(root / 'inputs/k1_39', {'reused_control': reused}, 'b' * 64)
                host.output_seal(root / 'outputs/K1_39', origin_sha)
                self.assertFalse((root / 'outputs/B600').exists())

    def test_remap_measures_escaped_roots_without_changing_mapping(self):
        import container_exec_i4b as worker
        import insert_t052 as insert
        import dryrun_t052 as dry
        rows = mapping()
        rows[22]['branch'] = 'g_cpu_sram.u_cpu_ram.dout[0][11]'
        nets = []
        for row in rows:
            raw = row['branch'].replace('[', r'\[').replace(']', r'\]')
            nets.append(Mock(getName=Mock(return_value=raw), isSpecial=Mock(return_value=False),
                             getSigType=Mock(return_value='SIGNAL'), getITerms=Mock(return_value=[])))
        block = Mock(getInsts=Mock(return_value=[]), getNets=Mock(return_value=nets))
        design = Mock(getBlock=Mock(return_value=block))
        with tempfile.TemporaryDirectory(dir=host.SCRATCH / 'checks') as temp:
            root = Path(temp)
            c.write(root / 'k1_base/clock_clone_spec.json', {'cells': []})
            c.write(root / 'before.json', rows)
            reader = worker.read

            def read(path):
                if str(path).endswith('manifest-324.json'):
                    return {'nets': [{'group': 'data_short'}]}
                return reader(path)

            with patch.object(worker, 'INPUT', root), patch.object(worker, 'read', side_effect=read), \
                    patch.object(insert, 'load_design', return_value=(Mock(), design)), \
                    patch.object(insert, 'map_by_functional_sinks', return_value=rows), \
                    patch.object(insert, 'signal_partition', return_value={}), \
                    patch.object(insert, 'contracted', return_value={}), \
                    patch.object(insert, 'partition_digest', return_value={}), \
                    patch.object(insert, 'tcl', return_value='0.125') as tcl, \
                    patch.object(dry, 'configure_grt'):
                worker.odb_remap({'state': {}, 'config': {}, 'output': str(root / 'remap'),
                                  'before_mapping': str(root / 'before.json')})
            self.assertEqual(c.read(root / 'remap/mapping.json'), rows)
            loads = c.read(root / 'remap/root_loads.json')
            self.assertEqual(len(loads), 320)
            self.assertTrue(all(r['pin_including_diode_pf'] == 0.125 for r in loads))
            names = c.read(root / 'remap/root_net_names.json')
            self.assertEqual(names[22]['odb_name'], r'g_cpu_sram.u_cpu_ram.dout\[0\]\[11\]')
            self.assertEqual(tcl.call_count, 320)
            self.assertIn('[llength $n] != 1', tcl.call_args_list[22].args[1])
            block.findNet.assert_not_called()

    def test_step_config_creates_writable_design_dir_before_load(self):
        import container_exec_i4b as worker
        module = types.ModuleType('openlane.flows.classic')
        module.Classic = types.SimpleNamespace(gating_config_vars={
            'Odb.HeuristicDiodeInsertion': ['RUN_HEURISTIC_DIODE_INSERTION']})
        with tempfile.TemporaryDirectory(dir=host.SCRATCH / 'checks') as temp:
            root = Path(temp)
            path = root / 'resolved.json'
            cfg = {'DESIGN_DIR': '/nonexistent/runtime', 'CTS_CLK_MAX_WIRE_LENGTH': 0,
                   'RUN_HEURISTIC_DIODE_INSERTION': False}
            c.write(path, cfg)
            with patch.object(worker, 'OUT', root / 'output'), \
                    patch.object(worker, 'STEP_CONFIG_SOURCE', path), \
                    patch.dict(sys.modules, {'openlane.flows.classic': module}):
                result = worker.step_config()
                self.assertTrue(Path(result['DESIGN_DIR']).is_dir())
                self.assertTrue((Path(result['DESIGN_DIR']) / 'ready.json').is_file())
                self.assertEqual(result['CTS_CLK_MAX_WIRE_LENGTH'], 600)
                self.assertEqual(c.read(root / 'output/step_config.json'), result)
                c.write(path, {**cfg, 'RUN_HEURISTIC_DIODE_INSERTION': True})
                with self.assertRaisesRegex(ValueError, 'must stay OFF'):
                    worker.step_config()

    def test_standard_step_rejects_unknown_id_and_existing_output(self):
        import container_exec_i4b as worker
        with tempfile.TemporaryDirectory(dir=host.SCRATCH / 'checks') as temp:
            root = Path(temp)
            with patch.object(worker, '_run_openlane_step') as run:
                for step_id in ('OpenROAD.DetailedRouting', c.STEPS[0]):
                    with self.assertRaises(ValueError):
                        worker.standard_step(step_id, root / 'state.json', root)
                run.assert_not_called()

    def failed_attempt(self, root):
        source = root / 'source.py'
        source.write_text('original source')
        doc = {'l70_post_insert_allowlist': [], 'registration_mode': 'execution',
               'files': [{'host': str(source), 'sha256': c.sha(source)}]}
        path = root / 'registration/pre_spec.json'
        c.write(path, doc)
        digest = c.sha(path)
        path.with_suffix('.sha256').write_text(digest + '  pre_spec.json\n')
        c.write(root / 'outputs/K1_39/host_timing.json', {'returncode': 1})
        c.write(root / 'outputs/K1_39/host_command.json', {'parent_pre_spec_sha256': digest})
        c.write(root / 'outputs/K1_39/initial/remap/mapping.json', mapping())
        c.write(root / 'inputs/original.json', {'keep': True})
        c.write(root / 'errors/k1-39.json', {'stage': 'k1-39'})
        c.write(root / 'results.json', {'parent_pre_spec_sha256': digest, 'pipeline_complete_valid': False,
                 'results': {name: {'status': 'CHƯA KIỂM', 'offline_screen_pass': None}
                             for name in ('K1_39', 'B600', 'B560')}})
        source.write_text('repaired source')
        return digest

    def test_archive_preserves_old_spec_logs_and_binds_next_attempt(self):
        with tempfile.TemporaryDirectory(dir=host.SCRATCH / 'checks') as temp:
            root = Path(temp)
            digest = self.failed_attempt(root)
            old = {str(p.relative_to(root)): c.sha(p) for p in root.rglob('*') if p.is_file()
                   and p.name != 'source.py'}
            with patch.object(host, 'SCRATCH', root), patch.object(host, 'REG', root / 'registration'), \
                    patch.object(host, 'INPUTS', root / 'inputs'):
                dest = host.archive_failed_attempt('Escaped root lookup failed before step37')
                self.assertEqual(dest, root / 'attempts/attempt-1')
                self.assertTrue(all(c.sha(dest / rel) == expected for rel, expected in old.items()))
                self.assertFalse((root / 'registration').exists())
                manifest = c.read(dest / 'archive.json')
                self.assertEqual(manifest['parent_pre_spec_sha256'], digest)
                self.assertEqual(len(manifest['registered_input_drift']), 1)
                self.assertEqual(host.prior_attempts()[0]['parent_pre_spec_sha256'], digest)
                # A new registration and a second failure never overwrite attempt-1.
                self.failed_attempt(root)
                second = host.archive_failed_attempt('Another unmeasured failure')
                self.assertEqual(second.name, 'attempt-2')
                self.assertEqual(len(host.prior_attempts()), 2)
                (dest / 'inputs/original.json').write_text('{}')
                with self.assertRaisesRegex(ValueError, 'Archived attempt changed'):
                    host.prior_attempts()

    def test_archive_refuses_measurements_success_and_empty_reason(self):
        with tempfile.TemporaryDirectory(dir=host.SCRATCH / 'checks') as temp:
            root = Path(temp)
            self.failed_attempt(root)
            with patch.object(host, 'SCRATCH', root), patch.object(host, 'REG', root / 'registration'), \
                    patch.object(host, 'INPUTS', root / 'inputs'):
                with self.assertRaisesRegex(ValueError, 'reason'):
                    host.archive_failed_attempt(' ')
                path = root / 'outputs/K1_39/host_timing.json'
                c.write(path, {'returncode': 0})
                with self.assertRaisesRegex(ValueError, 'nonzero'):
                    host.archive_failed_attempt('reason')
                c.write(path, {'returncode': 1})
                for extra in ('outputs/K1_39/37-odb-diodesonports/state_out.json',
                              'outputs/K1_39/job_done.json', 'outputs/B600/host_command.json',
                              'inputs/k1_39/seal.json', 'evaluation/current.json',
                              'outputs/K1_39/initial/remap/root_loads.json'):
                    c.write(root / extra, {})
                    with self.subTest(extra=extra), self.assertRaises(ValueError):
                        host.archive_failed_attempt('reason')
                    (root / extra).unlink()
                    # Remove only this fixture's empty parent; no production deletion.
                    if '37-' in extra or extra.startswith(('outputs/B600', 'inputs/k1_39')):
                        (root / extra).parent.rmdir()
                self.assertTrue((root / 'registration/pre_spec.json').is_file())
                self.assertFalse((root / 'attempts').exists())

    def test_archive_flag_cannot_mutate_dry_run_or_partial_stage(self):
        for args in (['--dry-run'], ['--stage', 'k1-39'], ['--stage', 'self-test']):
            with self.subTest(args=args), \
                    patch.object(sys, 'argv', ['run_fix4_i4b.py', *args, '--archive-failed-attempt', 'reason']), \
                    patch.object(host, 'archive_failed_attempt') as archive, \
                    patch.object(sys, 'stderr', Mock()):
                with self.assertRaises(SystemExit) as exc:
                    host.main()
                self.assertEqual(exc.exception.code, 2)
                archive.assert_not_called()

    def test_mapping_live_topology(self):
        original = mapping()
        c.validate_mapping(original, list(reversed(original)))
        for field, replacement in [('branch', 'changed'), ('branch_driver', 'other/X'),
                                   ('sinks', {}), ('mapped_nets', []), ('inferred', True),
                                   ('group', 'macro_output'), ('manifest_driver', 'd/X')]:
            with self.subTest(field=field):
                bad = copy.deepcopy(original)
                bad[0][field] = replacement
                with self.assertRaises(ValueError):
                    c.validate_mapping(original, bad)
        for bad in (original[:-1], [original[0]] * 320):
            with self.assertRaises(ValueError):
                c.validate_mapping(original, bad)

    def test_snapshot_uses_odb_methods(self):
        inst = Mock()
        inst.getName.return_value = '_19600_'
        inst.getMaster.return_value.getName.return_value = 'sky130_fd_sc_hd__buf_2'
        inst.getLocation.return_value = (100, 200)
        inst.getOrient.return_value = 'R0'
        inst.getPlacementStatus.return_value = 'FIRM'
        inst.isDoNotTouch.return_value = True
        block = Mock()
        block.getInsts.return_value = [inst]
        before = c.snapshot(block)
        self.assertEqual(before['_19600_'][1:], [[100, 200], 'R0', 'FIRM', True])
        inst.getLocation.return_value = (560, 200)
        self.assertNotEqual(before, c.snapshot(block))

    def test_prespec_hash_and_allowlist(self):
        with tempfile.TemporaryDirectory(dir=host.SCRATCH / 'checks') as temp:
            path = Path(temp) / 'pre_spec.json'
            c.write(path, {'l70_post_insert_allowlist': [], 'variants': {}})
            digest = c.sha(path)
            path.with_suffix('.sha256').write_text(digest)
            c.guarded_spec(path, digest)
            path.write_text(path.read_text() + ' ')
            with self.assertRaises(ValueError):
                c.guarded_spec(path, digest)
            c.write(path, {'l70_post_insert_allowlist': ['diode'], 'variants': {}})
            digest = c.sha(path)
            path.with_suffix('.sha256').write_text(digest)
            with self.assertRaises(ValueError):
                c.guarded_spec(path, digest)

    def test_missing_nonfinite_measurements(self):
        for value in (None, float('nan'), float('inf'), '0.0', True):
            with self.subTest(value=value), self.assertRaises(ValueError):
                c.number(value, 'load')
        for state in ({'metrics': {}}, {'metrics': {'route__antenna_violation__count': None}},
                      {'metrics': {'route__antenna_violation__count': -1}},
                      {'metrics': {'route__antenna_violation__count': 0.5}}):
            with self.assertRaises(ValueError):
                c.antenna_count(state)

    def test_strict_history_and_raw_float_gate(self):
        original = {'part_a_pass_code_formula': True, 'part_a_pass_gates918_formula': True,
                    'part_b_l70_pass': True}
        args = [original, 0.03, 0, True, True, 0, True, True]
        self.assertTrue(all(c.compose_verdict(*args).values()))
        for index, bad in ((1, 0.0300004), (2, 1), (3, False), (4, False),
                           (5, 1), (6, False), (7, False)):
            case = list(args)
            case[index] = bad
            with self.subTest(index=index):
                self.assertFalse(any(c.compose_verdict(*case).values()))
        for index in (1, 2, 3, 4, 5, 6, 7):
            case = list(args)
            case[index] = None
            with self.subTest(missing=index), self.assertRaises(ValueError):
                c.compose_verdict(*case)
        # A failed history gate must not short-circuit validation of later inputs.
        for index in (1, 2, 5):
            case = list(args)
            case[3], case[index] = False, None
            with self.assertRaises(ValueError):
                c.compose_verdict(*case)
        alternate = {**original, 'part_a_pass_code_formula': False}
        verdict = c.compose_verdict(alternate, *args[1:])
        self.assertFalse(verdict['code_formula'])
        self.assertTrue(verdict['gates918_formula'])

    def test_seal_mutation_and_extra_file(self):
        with tempfile.TemporaryDirectory(dir=host.SCRATCH / 'checks') as temp:
            root = Path(temp)
            (root / 'soc_top.odb').write_bytes(b'mock ODB')
            c.write(root / 'seal.json', {'parent_pre_spec_sha256': 'a' * 64,
                    'files': {'soc_top.odb': c.sha(root / 'soc_top.odb')}})
            (root / 'seal.sha256').write_text(c.sha(root / 'seal.json'))
            c.verify_seal(root, 'a' * 64)
            with self.assertRaises(ValueError):
                c.verify_seal(root, 'b' * 64)
            (root / 'unexpected').write_text('new')
            with self.assertRaises(ValueError):
                c.verify_seal(root, 'a' * 64)
            (root / 'unexpected').unlink()
            (root / 'soc_top.odb').write_bytes(b'changed')
            with self.assertRaises(ValueError):
                c.verify_seal(root, 'a' * 64)

    def test_derived_worker_is_bound_to_parent_and_frozen_odb(self):
        import container_exec_i4b as worker
        with tempfile.TemporaryDirectory(dir=host.SCRATCH / 'checks') as temp:
            root = Path(temp)
            frozen = root / 'k1_39'
            (frozen / 'frozen').mkdir(parents=True)
            (frozen / 'frozen/soc_top.odb').write_bytes(b'mock ODB39')
            c.write(frozen / 'clock_clone_spec.json', {'cells': []})
            files = {name: c.sha(frozen / name) for name in ('frozen/soc_top.odb', 'clock_clone_spec.json')}
            parent_sha = 'a' * 64
            c.write(frozen / 'seal.json', {'parent_pre_spec_sha256': parent_sha, 'files': files})
            (frozen / 'seal.sha256').write_text(c.sha(frozen / 'seal.json'))
            parent = {'variants': {'B600': {'target': 600}}}
            derived = {**parent, 'l70_post_insert_allowlist': [], 'parent_pre_spec_sha256': parent_sha,
                'k1_39_seal_sha256': c.sha(frozen / 'seal.json'),
                'k1_base': {'soc_top_odb_sha256': files['frozen/soc_top.odb'],
                            'clock_clone_spec_sha256': files['clock_clone_spec.json']}}
            path = root / 'worker_pre_spec.json'
            c.write(path, derived)
            path.with_suffix('.sha256').write_text(c.sha(path))
            with patch.object(worker, 'INPUT', root), patch.object(worker, 'guard', return_value=(parent, parent_sha)), \
                    patch.dict(os.environ, {}):
                worker.derived_guard()
                self.assertEqual(os.environ['I4B_WORKER_SHA256'], c.sha(path))
                derived['variants'] = {'B600': {'target': 560}}
                c.write(path, derived)
                path.with_suffix('.sha256').write_text(c.sha(path))
                with self.assertRaises(ValueError):
                    worker.derived_guard()

    def test_container_failure_still_checks_hashes(self):
        with tempfile.TemporaryDirectory(dir=host.SCRATCH / 'checks') as temp:
            root = Path(temp)
            output = root / 'output'
            with patch.object(host, 'SCRATCH', root), patch.object(host, 'guarded_spec'), \
                    patch.object(host, 'docker_command', return_value=(['mock-container'], output)), \
                    patch.object(host, '_verify_all_hashes', return_value={'protected_ok': True, 'evidence_ok': True}) as hashes, \
                    patch.object(subprocess, 'run', return_value=subprocess.CompletedProcess(['mock-container'], 9)):
                with self.assertRaisesRegex(ValueError, 'rc=9'):
                    host.run_container('k1-39', {'files': []}, 'a' * 64, root / 'registration')
                hashes.assert_called_once()
            self.assertEqual(c.read(output / 'host_timing.json')['returncode'], 9)
            self.assertFalse((output / 'output-seal.json').exists())

    def test_completed_output_may_not_change(self):
        with tempfile.TemporaryDirectory(dir=host.SCRATCH / 'checks') as temp:
            root = Path(temp)
            (root / 'worker.json').write_text('{}')
            host.output_seal(root, 'a' * 64, create=True)
            host.output_seal(root, 'a' * 64)
            (root / 'worker.json').write_text('{"edited":true}')
            with self.assertRaises(ValueError):
                host.output_seal(root, 'a' * 64)

    def test_successful_container_is_sealed_and_reused_without_launch(self):
        with tempfile.TemporaryDirectory(dir=host.SCRATCH / 'checks') as temp:
            root = Path(temp)
            output = root / 'output'
            def run(*args, **kwargs):
                c.write(output / 'job_done.json', {'complete': True})
                return subprocess.CompletedProcess(['mock-container'], 0)
            with patch.object(host, 'SCRATCH', root), patch.object(host, 'verify_host_inputs'), \
                    patch.object(host, 'guarded_spec'), patch.object(host, 'verify_control_seal'), \
                    patch.object(host, 'docker_command', return_value=(['mock-container'], output)), \
                    patch.object(host, '_verify_all_hashes', return_value={'protected_ok': True, 'evidence_ok': True}), \
                    patch.object(subprocess, 'run', side_effect=run) as launch:
                host.run_container('b600', {}, 'a' * 64, root)
                host.output_seal(output, 'a' * 64)
                host.run_container('b600', {}, 'a' * 64, root)
                self.assertEqual(launch.call_count, 1)
                (output / 'host_stdout.log').write_text('tampered')
                with self.assertRaisesRegex(ValueError, 'Completed output changed'):
                    host.run_container('b600', {}, 'a' * 64, root)
                self.assertEqual(launch.call_count, 1)

    def test_pin_access_eligibility_report_and_odb_identity(self):
        with tempfile.TemporaryDirectory(dir=host.SCRATCH / 'checks') as temp:
            root = Path(temp)
            output = root / 'outputs/B600'
            c.write(output / '40-soc-insertchannelwaypoints/soc_top.odb', {'fixture': 'ODB'})
            host.output_seal(output, 'a' * 64, create=True)
            results = {'B600': {'offline_screen_pass': True, 'parent_pre_spec_sha256': 'a' * 64},
                       'B560': {'offline_screen_pass': False}}
            c.write(root / 'evaluation/current.json', results)
            good = {'mpin_ap_count': 1, 'mpin_valid_ap_count': 1, 'pref_ap_count': 1}
            empty = {'mpin_ap_count': 0, 'mpin_valid_ap_count': 0, 'pref_ap_count': 0}
            report = {'odb_sha256': c.sha(output / '40-soc-insertchannelwaypoints/soc_top.odb'),
                'macro_output_buffers_count': 51, 'rows': [{'buffer': 'b' + str(n), 'group': 'g',
                    'sram_driver_pin': 's/dout' + str(n), 'sram_driver_ap': empty,
                    'pins': {'A': good, 'X': good}} for n in range(51)]}
            def run(stage, *args):
                self.assertEqual(stage, 'pin-b600')
                c.write(root / 'pins/B600/pin-access/pin_access_report.json', report)
            with patch.object(host, 'SCRATCH', root), patch.object(host, 'run_container', side_effect=run) as launch:
                host.pin_access({}, 'a' * 64, root)
                launch.assert_called_once()
                measured = c.read(root / 'evaluation/current.json')
                self.assertEqual(measured['B600']['pin_access']['buffer_signal_pins_pass_count'], 102)
                self.assertIsNone(measured['B600']['pin_access']['sram_driver_access_pass'])
                self.assertEqual(measured['B560']['pin_access']['status'], 'SKIPPED')
                report['odb_sha256'] = 'f' * 64
                with self.assertRaisesRegex(ValueError, 'wrong ODB'):
                    host.pin_access({}, 'a' * 64, root)

    def test_history_additions_do_not_exempt_l70(self):
        before = {'instances': {'clkbuf': ['sky130_fd_sc_hd__clkbuf_8', [0, 0], 'R0', 'FIRM'],
                                '_19600_': ['sky130_fd_sc_hd__buf_2', [100, 0], 'R0', 'PLACED']},
                  'terminal_nets': {'clkbuf/A': 'clk', 'clkbuf/X': 'nclk'}}
        after = copy.deepcopy(before)
        after['instances']['ANTENNA_1'] = ['sky130_fd_sc_hd__diode_2', [0, 0], 'R0', 'PLACED']
        after['terminal_nets']['ANTENNA_1/DIODE'] = 'nclk'
        after['instances']['hold1'] = ['sky130_fd_sc_hd__dlygate4sd3_1', [200, 0], 'R0', 'PLACED']
        after['terminal_nets']['hold1/A'] = 'data'
        after['terminal_nets']['hold1/X'] = 'out'
        after['instances']['_19600_'][1][0] += 460
        clone = {'cells': []}
        delta = boundary(before, after, clone)
        self.assertEqual(delta['changes_count'], 3)
        self.assertEqual(delta['xy_moved_count'], 1)
        stats = additions(delta, after, clone)
        self.assertEqual((stats['diode_count'], stats['hold_count'], stats['on_clock_count']), (1, 1, 1))
        self.assertEqual(len(stats['rows']), 2)

    def test_docker_command_is_confined_and_flocked(self):
        for stage in ('k1-39', 'b600', 'b560', 'pin-b600', 'pin-b560'):
            cmd, output = host.docker_command(stage, 'a' * 64, host.REG)
            self.assertEqual(cmd[:4], ['flock', str(c.HOME / '.openlane.lock'), 'docker', 'run'])
            for flag in ('--read-only', '--network=none', '--pull=never'):
                self.assertIn(flag, cmd)
            writable = [value for value in cmd if value.endswith(':rw')]
            self.assertEqual(writable, [str(output) + ':/out:rw'])
            self.assertTrue(output.is_relative_to(host.SCRATCH))
            self.assertEqual(cmd.count(c.IMAGE), 1)
            self.assertNotIn('42-soc-repairantennaspostdrt', ' '.join(cmd))
        with self.assertRaises(ValueError):
            host.docker_command('detailed-route', 'a' * 64, host.REG)

    def test_dry_run_cannot_launch_subprocess(self):
        doc = {'files': []}
        with patch.object(host, 'prepare', return_value=(doc, 'a' * 64, host.REG)), \
                patch.object(host, 'INPUTS', Path('/nonexistent-i4b-inputs')), \
                patch.object(host, 'write') as writer, \
                patch.object(subprocess, 'run', side_effect=AssertionError('Subprocess launched')):
            host.dry_run('all')
            commands = writer.call_args.args[1]['commands']
            self.assertEqual(len(commands), 5)
            self.assertIs(writer.call_args.args[1]['docker_started'], False)

    def test_json_rejects_duplicate_and_nan(self):
        with tempfile.TemporaryDirectory(dir=host.SCRATCH / 'checks') as temp:
            path = Path(temp) / 'bad.json'
            for content in ('{"sha": 1, "sha": 2}', '{"value": NaN}'):
                path.write_text(content)
                with self.assertRaises(ValueError):
                    c.read(path)

    def test_failed_pipeline_reports_missing_values_as_null(self):
        with tempfile.TemporaryDirectory(dir=host.SCRATCH / 'checks') as temp:
            root = Path(temp)
            with patch.object(host, 'SCRATCH', root), patch.object(host, 'INPUTS', root / 'inputs'), \
                    patch.object(host, '_verify_all_hashes', return_value={'protected_ok': True, 'evidence_ok': True}):
                result = host.report('a' * 64, [{'stage': 'k1-39', 'error': 'mock failure'}])
            self.assertEqual(set(result['results']), {'K1_39', 'B600', 'B560'})
            self.assertFalse(result['pipeline_complete_valid'])
            self.assertIsNone(result['selected'])
            for row in result['results'].values():
                self.assertIsNone(row['offline_screen_pass'])
                self.assertIsNone(row['pin_access'])
            self.assertIn('null — CHƯA KIỂM', (root / 'results.md').read_text())

    def test_snapshot_openlane_load_file_contract(self):
        import container_exec_i4b as worker
        with tempfile.TemporaryDirectory(dir=host.SCRATCH / 'checks') as temp:
            root = Path(temp)
            (root / 'remap').mkdir()
            c.write(root / 'remap/placement.json', {'x': ['buf', [1, 2], 'R0', 'FIRM', False]})
            (root / 'mock.odb').write_bytes(b'ODB')
            c.write(root / 'state.json', {'odb': str(root / 'mock.odb')})
            calls = []

            class Base:
                @classmethod
                def get_all_config_variables(cls):
                    return [types.SimpleNamespace(name=n) for n in ('DESIGN_NAME', 'PDK_ROOT', 'DESIGN_DIR')]

                @classmethod
                def load(cls, config_path, state_path, *, pdk_root):
                    self.assertIsInstance(config_path, str)
                    filtered = c.read(config_path)
                    self.assertEqual(filtered['DESIGN_NAME'], 'soc_top')
                    self.assertNotIn('UNRELATED', filtered)
                    calls.append((config_path, state_path, pdk_root))
                    return cls()

                def start(instance, *, step_dir):
                    dest = Path(step_dir)
                    dest.mkdir()
                    (dest / 'placement.tsv').write_text('x\tbuf\t1\t2\tR0\tFIRM\t0\n')

            module = types.ModuleType('openlane.steps.openroad')
            module.GlobalRouting = Base
            cfg = {'DESIGN_NAME': 'soc_top', 'PDK_ROOT': '/pdk', 'DESIGN_DIR': '/out/runtime', 'UNRELATED': 42}
            with patch.dict(sys.modules, {'openlane.steps.openroad': module}), \
                    patch.object(worker, 'step_config', return_value=cfg), patch.object(worker, 'guard'):
                worker.snapshot_read_current(root / 'state.json', root / 'read-current')
            self.assertEqual(len(calls), 1)
            self.assertTrue(c.read(root / 'read-current/comparison.json')['pass'])

    def test_candidate_has_no_post_insert_repair(self):
        import container_exec_i4b as worker
        with tempfile.TemporaryDirectory(dir=host.SCRATCH / 'checks') as temp:
            root = Path(temp)
            inp = root / 'inputs'
            mapping_rows = mapping()
            c.write(inp / 'k1_39/final/remap/mapping.json', mapping_rows)
            c.write(inp / 'k1_base/clock_clone_spec.json', {'cells': []})
            c.write(inp / 'k1_39/initial/remap/original_masters.json', {})
            dest = root / 'output'
            dest.mkdir()
            observed = []

            def odb(request, mode, label):
                observed.append(mode)
                if mode == 'insert':
                    c.write(Path(request['output']) / 'insertion.json', {
                        'mapping': mapping_rows, 'views': c.views(Path(request['output'])),
                        'buffers': [], 'swaps': [], 'pass2_converged': False, 'pass2_rounds': 3})
                if mode == 'sta-incremental':
                    out = Path(request['output'])
                    out.mkdir(parents=True)
                    (out / 'sta.stdout.log').write_text(
                        '[INFO GRT-0096] Final congestion report:\nTotal 1 1 0.0% 0 / 0 / 0\n')

            def antenna(state_path, output):
                self.assertEqual(state_path, dest / 'state_insert.json')
                return {'antenna_count': 0, 'used_for_sta_clock': False}

            with patch.object(worker, 'OUT', dest), patch.object(worker, 'INPUT', inp), \
                    patch.object(worker, 'derived_guard', return_value=({'variants': {'B600': {}}}, 'a' * 64)), \
                    patch.object(worker, 'config', return_value={}), \
                    patch.object(worker, 'phase_plan', return_value={}), \
                    patch.object(worker, 'call_odb', side_effect=odb), \
                    patch.object(worker, 'step_config'), patch.object(worker, 'audit'), \
                    patch.object(worker, 'standard_step', side_effect=AssertionError('Unexpected repair step')), \
                    patch.object(worker, 'measure_grt_antennas', side_effect=antenna), \
                    patch.dict(os.environ, {'I4B_PRE_SPEC_SHA256': 'b' * 64}):
                worker.candidate('B600')
            self.assertEqual(observed, ['insert', 'sta-incremental', 'sta-incremental',
                                        'sta-incremental', 'd36-equivalence'])
            self.assertEqual(c.read(dest / 'job_done.json')['grt_overflow_max'], 0)


def run_tests():
    checks = host.SCRATCH / 'checks'
    checks.mkdir(parents=True, exist_ok=True)
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(Contracts)
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    inherited = {}
    tmp = checks / 'tmp'
    tmp.mkdir(exist_ok=True)
    for name in ('evaluate_fix4_i4.py', 'insert_fix4_i4.py', 'insert_fix4_i4b.py'):
        proc = subprocess.run([sys.executable, '-B', str(HERE / name), '--self-test'],
                 capture_output=True, text=True, check=True,
                 env={**os.environ, 'TMPDIR': str(tmp), 'PYTHONDONTWRITEBYTECODE': '1'})
        inherited[name] = json.loads(proc.stdout)
    doc = {'new_test_methods': result.testsRun, 'new_test_failures': len(result.failures),
           'new_test_errors': len(result.errors), 'inherited': inherited, 'EDA_started': False}
    c.write(checks / 'selftest.json', doc)
    print(json.dumps(doc, indent=2))
    if not result.wasSuccessful():
        raise SystemExit(1)


if __name__ == '__main__':
    run_tests()
