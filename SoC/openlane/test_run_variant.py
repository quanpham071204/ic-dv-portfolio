"""Check the experiment wrapper's failure handling without launching Docker."""
from pathlib import Path
import os
import shutil
import subprocess
import tempfile
import unittest


class RunVariantTest(unittest.TestCase):
    def test_failure_propagation(self):
        cases = ((0, 0, 0, True), (2, 0, 0, False),
                 (0, 7, 0, False), (0, 0, 1, False))
        for flow, collector, analyzer, success in cases:
            with self.subTest(flow=flow, collector=collector, analyzer=analyzer), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                lane = root / 'openlane'
                (lane / 'nna').mkdir(parents=True)
                (lane / 'nna/config.json').write_text('{}')
                shutil.copyfile(Path(__file__).with_name('run_variant.sh'), lane / 'run_variant.sh')
                (lane / 'run_nna.sh').write_text(
                    'mkdir -p openlane/nna/runs/m6-50mhz-test/final\n'
                    'echo "{}" > openlane/nna/runs/m6-50mhz-test/final/metrics.json\n'
                    'exit "$TEST_FLOW_RC"\n')
                (lane / 'collect_reports.py').write_text(
                    'import os, sys\nsys.exit(int(os.environ["TEST_COLLECTOR_RC"]))\n')
                (lane / 'analyze_run.py').write_text(
                    'import os, sys\nfrom pathlib import Path\n'
                    'Path("analyzer-called").touch()\n'
                    'sys.exit(int(os.environ["TEST_ANALYZER_RC"]))\n')
                env = dict(os.environ, TEST_FLOW_RC=str(flow),
                           TEST_COLLECTOR_RC=str(collector), TEST_ANALYZER_RC=str(analyzer))
                result = subprocess.run(['bash', str(lane / 'run_variant.sh'), 'test'],
                                        cwd=root, env=env, capture_output=True, text=True)
                self.assertEqual(result.returncode == 0, success, result.stdout + result.stderr)
                self.assertEqual((root / 'analyzer-called').exists(), collector == 0)
                self.assertEqual((root / 'reports/m6/openlane-test.exit').read_text().strip(), str(flow))
                # A repeated tag must preserve existing evidence and stop before running.
                repeated = subprocess.run(['bash', str(lane / 'run_variant.sh'), 'test'],
                                          cwd=root, env=env, capture_output=True, text=True)
                self.assertEqual(repeated.returncode, 2)


if __name__ == '__main__':
    unittest.main()
