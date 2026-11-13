"""Regression checks for analyze_run.py: pins must be grouped into nets and
a run with anything missing or violating must never be reported clean."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPT = Path(__file__).with_name('analyze_run.py')

NETLIST = r'''module nna (a, y);
 input a;
 output y;
 wire n1;
 wire n2;
 wire \u.sig[1] ;
 sky130_fd_sc_hd__nor2_1 _10_ (.A(a),
    .B(a),
    .Y(n1));
 sky130_fd_sc_hd__buf_1 max_cap1 (.A(n1),
    .X(\u.sig[1] ));
 sky130_fd_sc_hd__o211a_1 _11_ (.A1(n1),
    .A2(\u.sig[1] ),
    .B1(a),
    .C1(a),
    .X(y));
 sky130_fd_sc_hd__inv_2 _12_ (.A(\u.sig[1] ),
    .Y(n2));
 sky130_fd_sc_hd__decap_3 FILLER_0_1 ();
endmodule
'''

CHECKS_MAX_SS = '''
===========================================================================
report_checks -unconstrained
===========================================================================
max slew

Pin                                        Limit        Slew       Slack
------------------------------------------------------------------------
_11_/A1                                 0.750000    0.852905   -0.102905 (VIOLATED)
_10_/Y                                  0.750000    0.852882   -0.102882 (VIOLATED)
max_cap1/A                              0.750000    0.852882   -0.102882 (VIOLATED)
_12_/A                                  0.750000    0.760000   -0.010000 (VIOLATED)

max fanout

Pin                                   Limit Fanout  Slack
---------------------------------------------------------
_10_/Y                                   10     18     -8 (VIOLATED)
max_cap1/X                               10     11        (VIOLATED)

max capacitance

Pin                                        Limit         Cap       Slack
------------------------------------------------------------------------
max_cap1/X                              0.200000    0.229237   -0.029237 (VIOLATED)

===========================================================================
max slew violation count 4
max fanout violation count 1
max cap violation count 1
'''

CHECKS_NOM_SS = '''
max slew

Pin                                        Limit        Slew       Slack
------------------------------------------------------------------------
_10_/Y                                  0.750000    0.777515   -0.027515 (VIOLATED)
max_cap1/A                              0.750000    0.777515   -0.027515 (VIOLATED)

===========================================================================
max slew violation count 2
'''

CHECKS_CLEAN = '''
===========================================================================
max slew violation count 0
max fanout violation count 0
max cap violation count 0
'''

ANTENNA = '''┏━━━┳━━━┓
┃ P / R ┃ Partial ┃ Required ┃ Net          ┃ Pin      ┃ Layer ┃
┡━━━╇━━━┩
│ 2.07  │ 829.77  │ 400.00   │ u.sig[1\\]    │ _12_/A   │ met3  │
│ 1.10  │ 438.66  │ 400.00   │ u.sig[1\\]    │ _11_/A2  │ met3  │
│ 1.04  │ 415.49  │ 400.00   │ n1           │ _11_/A1  │ met1  │
└───┴───┘
'''

ANTENNA_EMPTY = '''┏━━━┳━━━┓
┃ P / R ┃ Partial ┃ Required ┃ Net ┃ Pin ┃ Layer ┃
┡━━━╇━━━┩
└───┴───┘
'''


def metrics(slew=0, cap=0, antenna=0):
    values = dict.fromkeys([
        'timing__setup_vio__count', 'timing__hold_vio__count',
        'magic__drc_error__count', 'klayout__drc_error__count',
        'route__drc_errors', 'design__lvs_error__count'], 0)
    values.update({
        'design__max_slew_violation__count': slew,
        'design__max_cap_violation__count': cap,
        'antenna__violating__nets': antenna, 'antenna__violating__pins': antenna,
        'timing__setup__ws__corner:max_ss_100C_1v60': 1.7165,
        'timing__hold__ws__corner:max_ss_100C_1v60': 0.84,
        'timing__setup__ws__corner:nom_ss_100C_1v60': 2.0,
        'timing__hold__ws__corner:nom_ss_100C_1v60': 0.0812,
        'design__instance__area': 100.0, 'design__instance__count': 4,
    })
    for corner in ('max_ss_100C_1v60', 'nom_ss_100C_1v60'):
        for key in ('timing__setup_vio__count', 'timing__hold_vio__count',
                    'design__max_slew_violation__count', 'design__max_cap_violation__count'):
            values[key + '__corner:' + corner] = values[key]
    return values


def build(root, checks, antenna, values, final=False):
    run = root / 'm6-50mhz-t1'
    (run / '53-openroad-fillinsertion').mkdir(parents=True)
    (run / '53-openroad-fillinsertion/nna.nl.v').write_text(NETLIST)
    (run / 'resolved.json').write_text(json.dumps({'STA_CORNERS': list(checks)}))
    (run / 'flow.exit').write_text('0\n')
    for corner, text in checks.items():
        (run / '56-openroad-stapostpnr' / corner).mkdir(parents=True)
        (run / '56-openroad-stapostpnr' / corner / 'checks.rpt').write_text(text)
    (run / '47-openroad-checkantennas-1/reports').mkdir(parents=True)
    (run / '47-openroad-checkantennas-1/reports/antenna_summary.rpt').write_text(antenna, encoding='utf-8')
    (run / '76-misc-reportmanufacturability').mkdir(parents=True)
    (run / '76-misc-reportmanufacturability/state_out.json').write_text(json.dumps({'metrics': values}))
    if final:
        (run / 'final').mkdir()
        (run / 'final/metrics.json').write_text(json.dumps(values))
    return run


def analyse(run, *extra):
    command = [sys.executable, str(SCRIPT), str(run), '--json', '--check',
               '--console-log', str(run / 'none.log'), '--exit-file', str(run / 'flow.exit'), *extra]
    result = subprocess.run(command, capture_output=True, text=True)
    return result.returncode, json.loads(result.stdout)


class AnalyseRunTest(unittest.TestCase):
    def test_pins_are_grouped_into_nets(self):
        with tempfile.TemporaryDirectory() as directory:
            run = build(Path(directory),
                        {'max_ss_100C_1v60': CHECKS_MAX_SS, 'nom_ss_100C_1v60': CHECKS_NOM_SS},
                        ANTENNA, metrics(slew=4, cap=1, antenna=2))
            status, result = analyse(run)
            self.assertEqual(status, 1)
            self.assertFalse(result['clean'])
            self.assertEqual([item['net'] for item in result['slew_nets']], ['n1', 'u.sig[1]'])
            n1 = result['slew_nets'][0]
            self.assertEqual(n1['pin_count'], 3)                       # 3 pins, one net
            self.assertEqual(n1['driver'], {'instance': '_10_', 'pin': 'Y', 'cell': 'nor2_1'})
            self.assertEqual(n1['loads'], {'buf_1': 1, 'o211a_1': 1})
            self.assertEqual(sorted(n1['corners']), ['max_ss_100C_1v60', 'nom_ss_100C_1v60'])
            self.assertAlmostEqual(n1['worst'], 0.852905)
            self.assertEqual(n1['percent_over'], 13.7)
            sig = result['slew_nets'][1]
            self.assertEqual(sig['driver']['cell'], 'buf_1')            # escaped net name resolved
            self.assertEqual(sig['loads'], {'inv_2': 1, 'o211a_1': 1})
            self.assertEqual([item['net'] for item in result['cap_nets']], ['u.sig[1]'])
            self.assertEqual(result['fanout_pins_over_limit'], 2)      # one row has an empty slack column
            self.assertEqual([(item['net'], len(item['pins'])) for item in result['antenna_nets']],
                             [('u.sig[1]', 2), ('n1', 1)])
            self.assertAlmostEqual(result['antenna_nets'][0]['worst_ratio'], 2.07)
            self.assertAlmostEqual(result['worst_hold_slack_ns'], 0.0812)
            self.assertFalse(result['final_directory_present'])

    def test_slew_limit_override(self):
        with tempfile.TemporaryDirectory() as directory:
            run = build(Path(directory),
                        {'max_ss_100C_1v60': CHECKS_MAX_SS, 'nom_ss_100C_1v60': CHECKS_NOM_SS},
                        ANTENNA_EMPTY, metrics(slew=4, cap=1))
            _status, result = analyse(run, '--slew-limit', '0.80')
            self.assertEqual([item['net'] for item in result['slew_nets']], ['n1'])
            self.assertEqual(list(result['slew_nets'][0]['corners']), ['max_ss_100C_1v60'])
            self.assertEqual(result['slew_nets'][0]['limit'], 0.8)

    def test_clean_needs_final_directory_and_every_report(self):
        with tempfile.TemporaryDirectory() as directory:
            run = build(Path(directory), {'max_ss_100C_1v60': CHECKS_CLEAN}, ANTENNA_EMPTY, metrics(), final=True)
            status, result = analyse(run)
            self.assertEqual(status, 0)
            self.assertTrue(result['clean'])
            self.assertEqual(result['slew_nets'], [])
            # Same reports without final/: the flow stopped, so not clean.
            (run / 'final/metrics.json').unlink()
            status, result = analyse(run)
            self.assertEqual(status, 1)
            self.assertIn('flow produced no final/ directory', result['problems'])
            # A missing antenna report must not read as zero violations.
            (run / '47-openroad-checkantennas-1/reports/antenna_summary.rpt').unlink()
            status, result = analyse(run)
            self.assertEqual(status, 1)
            self.assertIn('antenna summary missing', result['problems'])

    def test_exit_code_and_deferred_errors(self):
        with tempfile.TemporaryDirectory() as directory:
            run = build(Path(directory), {'max_ss_100C_1v60': CHECKS_CLEAN}, ANTENNA_EMPTY, metrics(), final=True)
            log = Path(directory) / 'console.log'
            log.write_text('[11:48:05] ERROR    The following error was encountered while    __main__.py:187\n'
                           '                    running the flow:\n'
                           '                    One or more deferred errors were\n'
                           '                    encountered:\n'
                           '                    Max Slew violations found in the following\n'
                           '                    corners:\n'
                           '                    * max_ss_100C_1v60\n'
                           '[11:48:05] ERROR    OpenLane will now quit.                      __main__.py:188\n')
            code = Path(directory) / 'console.exit'
            code.write_text('2\n')
            command = [sys.executable, str(SCRIPT), str(run), '--json', '--check',
                       '--console-log', str(log), '--exit-file', str(code)]
            completed = subprocess.run(command, capture_output=True, text=True)
            result = json.loads(completed.stdout)
            self.assertEqual(completed.returncode, 1)
            self.assertEqual(result['exit_code'], 2)
            self.assertEqual(result['deferred_errors'],
                             ['Max Slew violations found in the following', 'corners:', '* max_ss_100C_1v60'])
            self.assertIn('flow exit code 2', result['problems'])

    def test_missing_or_conflicting_electrical_metrics_never_pass(self):
        keys = ('design__max_slew_violation__count', 'design__max_cap_violation__count',
                'antenna__violating__nets', 'antenna__violating__pins')
        for key in keys:
            for value in (None, 1):
                with self.subTest(key=key, value=value), tempfile.TemporaryDirectory() as directory:
                    values = metrics()
                    values[key] = value
                    run = build(Path(directory), {'max_ss_100C_1v60': CHECKS_CLEAN},
                                ANTENNA_EMPTY, values, final=True)
                    status, result = analyse(run)
                    self.assertEqual(status, 1)
                    self.assertTrue(any(key in problem for problem in result['problems']))

    def test_missing_corner_or_truncated_report_never_pass(self):
        for fault in ('missing report', 'truncated report', 'missing metric', 'negative slack', 'unknown exit'):
            with self.subTest(fault=fault), tempfile.TemporaryDirectory() as directory:
                values = metrics()
                run = build(Path(directory), {'max_ss_100C_1v60': CHECKS_CLEAN},
                            ANTENNA_EMPTY, values, final=True)
                checks = run / '56-openroad-stapostpnr/max_ss_100C_1v60/checks.rpt'
                if fault == 'missing report':
                    checks.unlink()
                elif fault == 'truncated report':
                    checks.write_text('max slew\n')
                elif fault == 'unknown exit':
                    (run / 'flow.exit').unlink()
                else:
                    key = 'timing__setup__ws__corner:max_ss_100C_1v60'
                    values[key] = None if fault == 'missing metric' else -0.01
                    (run / 'final/metrics.json').write_text(json.dumps(values))
                status, result = analyse(run)
                self.assertEqual(status, 1)
                self.assertFalse(result['clean'])

    def test_diagnostic_override_cannot_certify_signoff(self):
        with tempfile.TemporaryDirectory() as directory:
            run = build(Path(directory), {'max_ss_100C_1v60': CHECKS_CLEAN},
                        ANTENNA_EMPTY, metrics(), final=True)
            status, result = analyse(run, '--slew-limit', '1.0')
            self.assertEqual(status, 1)
            self.assertIn('slew override is diagnostic only; signoff uses original limits', result['problems'])


if __name__ == '__main__':
    unittest.main()
