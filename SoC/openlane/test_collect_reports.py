"""Regression checks: missing evidence must never become a clean signoff."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPT = Path(__file__).with_name('collect_reports.py')


class CollectorTest(unittest.TestCase):
    def test_missing_nonzero_and_unknown_status(self):
        with tempfile.TemporaryDirectory() as directory:
            run = Path(directory) / 'run'
            out = Path(directory) / 'out'
            (run / 'final/gds').mkdir(parents=True)
            (run / 'final/gds/nna.gds').write_bytes(b'test fixture, not a real GDS')
            (run / 'resolved.json').write_text(json.dumps({'CLOCK_PERIOD': 20, 'STA_CORNERS': ['test']}))
            metrics = dict.fromkeys([
                'magic__drc_error__count', 'klayout__drc_error__count',
                'design__lvs_error__count', 'route__drc_errors',
                'antenna__violating__nets', 'antenna__violating__pins',
                'timing__setup_vio__count', 'timing__hold_vio__count',
                'design__max_cap_violation__count', 'design__max_slew_violation__count',
                'timing__setup_vio__count__corner:test', 'timing__hold_vio__count__corner:test',
                'design__max_cap_violation__count__corner:test', 'design__max_slew_violation__count__corner:test',
            ], 0)
            metrics.update({'timing__setup__ws__corner:test': 1,
                            'timing__hold__ws__corner:test': .1,
                            'design__instance__area': 1, 'design__die__area': 2,
                            'design__core__area': 2, 'design__instance__count': 1})

            def collect(status=True):
                (run / 'final/metrics.json').write_text(json.dumps(metrics))
                command = [sys.executable, str(SCRIPT), str(run), str(out), '--check']
                if status:
                    command += ['--command-exit-code', '0']
                result = subprocess.run(command, capture_output=True, text=True)
                return result.returncode, json.loads((out / 'summary.json').read_text())

            self.assertEqual(collect()[0], 0)
            metrics['design__max_slew_violation__count'] = 41
            status, summary = collect()
            self.assertEqual(status, 1)
            self.assertEqual(summary['violations']['design__max_slew_violation__count'], 41)
            del metrics['design__max_slew_violation__count']
            status, summary = collect()
            self.assertEqual(status, 1)
            self.assertIn('design__max_slew_violation__count', summary['missing_metrics'])
            self.assertFalse(summary['signoff_metrics_clean'])
            metrics['design__max_slew_violation__count'] = 0
            status, summary = collect(False)
            self.assertEqual(status, 1)
            self.assertIsNone(summary['command_exit_code'])


if __name__ == '__main__':
    unittest.main()
