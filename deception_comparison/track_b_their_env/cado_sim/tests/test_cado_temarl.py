# -*- coding: utf-8 -*-
"""Rules of TEMARL in CADO's simulator (DESIGN.md CB1-CB9). Run with this folder's venv:

    deception_comparison/track_b_their_env/cado_sim/venv/Scripts/python.exe -m unittest discover \
        -s deception_comparison/track_b_their_env/cado_sim/tests
"""
import hashlib
import sys
import unittest
from pathlib import Path

import numpy as np
import torch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import cado_temarl as C  # noqa: E402


class TheirCodeUnchanged(unittest.TestCase):
    def test_simulator_file_matches_the_authors_manifest(self):
        f = C.S1_CODE / "run_experiments.py"
        sums = (C.S1_CODE.parent / "SHA256SUMS.txt").read_text(encoding="utf-8")
        digest = hashlib.sha256(f.read_bytes().replace(b"\r\n", b"\n")).hexdigest()
        raw = hashlib.sha256(f.read_bytes()).hexdigest()
        self.assertTrue(digest in sums or raw in sums)


class Observation(unittest.TestCase):
    def test_latent_fields_never_enter(self):                       # CB2
        e = C.episode(100, "office", "credential")[0]
        o = C.obs(e)
        for k, v in (("malicious", not e["malicious"]), ("ideal", 3), ("capture_draw", 0.0),
                     ("fault_draw", 0.5), ("tactic", "web"), ("stage", 3), ("risk", 0.99)):
            np.testing.assert_array_equal(C.obs({**e, k: v}), o)
        self.assertEqual(o.shape, (C.OBS_DIM,))

    def test_no_observed_field_reveals_the_label(self):             # CB2, code review 2026-11-30
        """For every observed field, benign and malicious alerts overlap: no threshold on one field
        separates them perfectly (stage and risk did; both are removed)."""
        ben, mal = [], []
        for s in list(C.VAL_SEEDS)[:5]:
            for sc, at in C.COMBOS:
                for e in C.episode(s, sc, at):
                    (mal if e["malicious"] else ben).append(C.obs(e))
        ben, mal = np.stack(ben), np.stack(mal)
        for j in range(C.OBS_DIM):
            overlap = min(ben[:, j].max(), mal[:, j].max()) - max(ben[:, j].min(), mal[:, j].min())
            if np.ptp(np.concatenate([ben[:, j], mal[:, j]])) > 0:      # constant fields reveal nothing
                self.assertGreater(overlap, 0.0, f"observed field {j} separates benign from malicious")

    def test_window_is_past_only(self):
        o = np.arange(5 * C.OBS_DIM, dtype=np.float32).reshape(5, C.OBS_DIM)
        x, m = C.window(o, 3)
        self.assertEqual(int(m.sum()), 3)
        np.testing.assert_array_equal(x[-1], o[2])
        self.assertFalse(any(np.array_equal(r, o[3]) for r in x))


class Encoder(unittest.TestCase):
    def test_causal_and_padding_isolated(self):                    # CB3
        torch.manual_seed(0)
        enc = C.AlertEncoder().eval()
        x = torch.randn(1, C.W, C.OBS_DIM)
        m = torch.ones(1, C.W)
        m[0, :5] = 0.0
        x[0, :5] = 0.0
        a = enc.states(x, m)
        x2 = x.clone()
        x2[0, 10] += 5.0                                            # change a later alert
        b = enc.states(x2, m)
        torch.testing.assert_close(a[0, 5:10], b[0, 5:10])         # earlier positions unaffected
        x3 = x.clone()
        x3[0, :5] = 7.0                                             # change the padding
        torch.testing.assert_close(enc.states(x3, m)[0, 5:], a[0, 5:])
        self.assertFalse(bool(torch.isnan(a).any()))

    def test_empty_history_gives_zero_h(self):
        enc = C.AlertEncoder().eval()
        h = enc(torch.zeros(1, C.W, C.OBS_DIM), torch.zeros(1, C.W))
        self.assertEqual(float(h.abs().sum()), 0.0)


class Evaluation(unittest.TestCase):
    def test_evaluation_seeds_blocked(self):                        # CB8
        agent = C.Agent(C.ActorCritic(), None, False)
        with self.assertRaises(PermissionError):
            C.evaluate(agent, [0])
        self.assertIs(C.R.choose_action.__name__, "choose_action")

    def test_routes_only_temarl_and_restores(self):
        agent = C.Agent(C.ActorCritic(), None, False)
        original = C.R.choose_action
        rows = C.evaluate(agent, [100])
        self.assertEqual(len(rows), len(C.R.SCENARIOS) * len(C.R.ATTACKERS))
        self.assertIs(C.R.choose_action, original)
        cado = C.R.evaluate_episode(100, "office", "credential", "CADO")
        self.assertGreater(cado["utility"], 0.0)                    # CADO's own policies untouched

    def test_same_seed_same_training(self):
        a = C.train(1, 3840, None, False, n_evals=1)
        b = C.train(1, 3840, None, False, n_evals=1)
        self.assertEqual(a["curve"], b["curve"])


if __name__ == "__main__":
    unittest.main()
