import importlib.util
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('reuse', ROOT / 'experiments/publishing/reuse_artifacts.py')
reuse = importlib.util.module_from_spec(spec)
spec.loader.exec_module(reuse)


class RecoveryTests(unittest.TestCase):
    def test_initial_suite_requires_complete_standard_set(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(reuse, 'api', return_value={'workflow_runs': []}):
            with self.assertRaisesRegex(RuntimeError, 'incomplete first publication for noble'):
                reuse.recover(Path(tmp), 'noble')

    def test_refresh_drops_retired_package_only_and_preserves_previous_versions(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(reuse, 'api', return_value={'workflow_runs': []}):
            root = Path(tmp)
            identities = {'retired.deb': 'browserclaw', 'old.deb': 'codex',
                          'extra.deb': 'xemu-perf', 'other.deb': 'unrelated'}
            for filename in identities:
                (root / filename).touch()
            def fields(path):
                return identities[path.name], 'amd64', '1'
            with patch.object(reuse.merge, 'fields', side_effect=fields):
                reuse.recover(root, 'noble')
            self.assertEqual({p.name for p in root.iterdir()}, {'old.deb', 'extra.deb', 'other.deb'})
