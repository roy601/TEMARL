import unittest
from unittest.mock import patch
import helpers
from eemarl.device import preflight

class TestDevice(unittest.TestCase):
    def test_explicit_cpu(self):
        self.assertEqual(preflight('cpu')['device'], 'cpu')

    def test_cuda_unavailable_never_falls_back(self):
        with patch('torch.cuda.is_available', return_value=False):
            with self.assertRaisesRegex(RuntimeError, 'CPU fallback is disabled'):
                preflight('cuda')
