import unittest
from pathlib import Path
from unittest.mock import patch
import helpers
from eemarl import paths
from eemarl.encoders import registry

class TestStandalone(unittest.TestCase):
    def test_source_root_is_package(self):
        self.assertEqual(paths.REPO, Path(__file__).resolve().parents[1])
        self.assertEqual(Path(registry.port.REPO).resolve(), paths.ROOT.resolve())
        for name in ('steps.jsonl', 'vocab.json'):
            self.assertTrue((paths.ROOT / 'camlds_real' / 'out' / name).is_file())

    def test_external_checkpoint_is_rejected(self):
        record = {'checkpoint': str(paths.ROOT.parent / 'external.pt')}
        with patch.object(paths, 'read_json', return_value=record), patch.object(Path, 'exists', return_value=True):
            with self.assertRaisesRegex(RuntimeError, 'standalone training'):
                registry.load('allpos', {'fold': 'dummy'}, 0)
            self.assertFalse(registry.complete('allpos', 'dummy', 0))

    def test_missing_record_requires_training(self):
        with patch.object(paths, 'read_json', side_effect=FileNotFoundError):
            self.assertFalse(registry.complete('allpos', 'dummy', 0))
