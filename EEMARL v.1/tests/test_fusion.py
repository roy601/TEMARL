# -*- coding: utf-8 -*-
"""The seven mandatory gated-fusion tests (correction prompt Section 2). A failure invalidates the gated arms."""
import tempfile
import unittest
from pathlib import Path

import numpy as np
import torch

import helpers as H
from eemarl.fusion import gmu
from eemarl.marl import evaluate as EV

E = H.E


def _inputs(n=64, seed=0):
    g = torch.Generator().manual_seed(seed)
    local = torch.rand((n, E.LOCAL_DIM), generator=g)
    local[:, E.O_SIGHTED] = (torch.rand(n, generator=g) > 0.5).float()
    h = torch.randn((n, gmu.H_DIM), generator=g)
    return local, h


def _one(x):
    """Recent-error factor 1 (neutral): these tests exercise the gate, not the recent-error factor."""
    return torch.ones(len(x))


class MandatoryFusionTests(unittest.TestCase):
    def test_1_changing_h_changes_history_arm(self):
        torch.manual_seed(0)
        actor = gmu.GatedActor(True)
        actor.configure_reliability(H.smoke_encoder("allpos")[0])
        s, h = _inputs()
        self.assertFalse(torch.allclose(actor(s, h, recent=_one(s)), actor(s, h + 1.0, recent=_one(s))))

    def test_2_changing_s_changes_output(self):
        torch.manual_seed(0)
        for actor in (gmu.GatedActor(True), gmu.GatedActor(False)):
            s, h = _inputs()
            self.assertFalse(torch.allclose(actor(s, h), actor(torch.rand_like(s), h)))

    def test_3_zeroing_h_changes_trained_history_arm(self):
        """Trained allpos actor (smoke budget), real validation states and real h rows."""
        res = H.tiny_train("allpos_MAPPO")
        actor, bank = res["actor"], res["bank"]
        f = H.fold0()
        va = H.specs(H.P.runs(f, "val"), H.R.VAL_SEED, 1)
        tab = bank.table(va[0])
        from eemarl.fusion.reliability import RecentError
        rcol = RecentError.from_actor(actor).column(tab, va[0].commands, va[0].horizon)
        env = __import__("eemarl.envs.env", fromlist=["EEMARLEnv"]).EEMARLEnv(H.cfg(), 64).reset(va[0])
        diffs = []
        with torch.no_grad():
            while not env.done:
                L = torch.as_tensor(env.local_obs())
                h = torch.as_tensor(np.repeat(tab[env.t][None], E.N_AGENTS, 0))
                r = torch.full((E.N_AGENTS,), float(rcol[env.t]))
                diffs.append(float((actor(L, h, recent=r) - actor(L, torch.zeros_like(h), recent=r)).abs().max()))
                env.step(actor(L, h, recent=r).argmax(-1).numpy())
        self.assertGreater(max(diffs[1:]), 1e-6)       # step 0 has h = 0 by construction

    def test_4_nohistory_invariant_to_h(self):
        torch.manual_seed(0)
        actor = gmu.GatedActor(False)
        s, h = _inputs()
        out = actor(s, h)
        for k in range(3):
            self.assertTrue(torch.equal(out, actor(s, torch.randn_like(h) * (k + 1) * 10)))
        trained = H.tiny_train("NoHistory_MAPPO")["actor"]
        self.assertTrue(torch.equal(trained(s, h), trained(s, torch.zeros_like(h))))

    def test_5_gate_gets_gradients_and_changes(self):
        torch.manual_seed(0)
        actor = gmu.GatedActor(True)
        actor.configure_reliability(H.smoke_encoder("allpos")[0])
        before = [p.detach().clone() for p in gmu.gate_parameters(actor)]
        s, h = _inputs()
        opt = torch.optim.Adam(actor.parameters(), lr=1e-2)
        loss = torch.nn.functional.cross_entropy(actor(s, h, recent=_one(s)),
                                                 torch.randint(0, E.N_ACTIONS, (len(s),)))
        loss.backward()
        self.assertTrue(all(p.grad is not None and float(p.grad.abs().sum()) > 0
                            for p in gmu.gate_parameters(actor)))
        opt.step()
        self.assertTrue(all(not torch.equal(a, b) for a, b in zip(before, gmu.gate_parameters(actor))))
        res = H.tiny_train("allpos_MAPPO")                 # and inside real PPO training
        self.assertGreater(res["parameter_change"]["gate_selected_vs_init_l2"], 0.0)

    def test_6_runtime_actor_path_invokes_fusion(self):
        calls = {"trunk": 0, "gate": 0}
        res = H.tiny_train("allpos_MAPPO")
        actor = res["actor"]
        self.assertIsInstance(actor, gmu.GatedActor)
        h1 = actor.trunk.register_forward_hook(lambda *a: calls.__setitem__("trunk", calls["trunk"] + 1))
        h2 = actor.trunk.gate.register_forward_hook(lambda *a: calls.__setitem__("gate", calls["gate"] + 1))
        try:
            f = H.fold0()
            va = H.specs(H.P.runs(f, "val"), H.R.VAL_SEED, 1)
            rows, tr = EV.evaluate(actor, va, res["bank"].tables(va), H.cfg(), trace=True)
        finally:
            h1.remove()
            h2.remove()
        self.assertGreater(calls["trunk"], 0)
        self.assertEqual(calls["trunk"], calls["gate"])
        self.assertTrue(np.isfinite(tr["gate_mean"]).all())     # gate statistics logged at every step
        # and inside the training rollout and PPO update
        from eemarl import arms
        from eemarl.marl import trainer
        seen = {"n": 0}
        orig = gmu.GatedActor.forward

        def spy(self, *a, **k):
            seen["n"] += 1
            return orig(self, *a, **k)
        gmu.GatedActor.forward = spy
        try:
            trainer.train(arms.get("NoHistory_IPPO"), None, H.cfg(), H.P.runs(f, "train"), va, 0, 4 * 16,
                          H.R.data.W, hp=H.tiny_hp(1))
        finally:
            gmu.GatedActor.forward = orig
        self.assertGreater(seen["n"], 16)

    def test_7_checkpoint_reloads_gate_exactly(self):
        actor = H.tiny_train("allpos_MAPPO")["actor"]
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "actor.pt"
            torch.save(actor.state_dict(), p)
            new = gmu.GatedActor(True)
            new.load_state_dict(torch.load(p, map_location="cpu"))
        for a, b in zip(gmu.gate_parameters(actor), gmu.gate_parameters(new)):
            self.assertTrue(torch.equal(a, b))
        s, h = _inputs()
        new.eval()
        actor.eval()
        self.assertTrue(torch.equal(actor(s, h, True, recent=_one(s))[1], new(s, h, True, recent=_one(s))[1]))
        self.assertEqual(float(actor.reliability_prior), float(new.reliability_prior))   # buffers reload too


class FusionIdentity(unittest.TestCase):
    def test_formula_matches_documentation(self):
        """z = g * a + (1 - g) * b with a = state branch, b = history branch (g weights the state)."""
        torch.manual_seed(1)
        actor = gmu.GatedActor(True)
        actor.configure_reliability(H.smoke_encoder("allpos")[0])
        s, h = _inputs(8)
        tr = actor.trunk
        a, b = tr.branch_state(s), tr.branch_intent(h)
        g = tr.gate(torch.cat([a, b, torch.full((8, 1), 0.5), s[:, E.O_SIGHTED:E.O_SIGHTED + 1]], -1))
        z, g2, _ = tr(torch.cat([s, h], -1))
        self.assertTrue(torch.allclose(z, g * a + (1 - g) * b))
        self.assertTrue(torch.allclose(g, g2))
        self.assertAlmostEqual(float(tr.gate[0].bias.mean()), gmu.GATE_BIAS)

    def test_concat_capacity_matches_gate(self):
        gated = gmu.n_params(gmu.GatedActor())
        concat = gmu.n_params(gmu.ConcatActor())
        self.assertLess(abs(gated-concat)/gated,0.02)

    def test_gate_reads_no_future_or_hidden_state(self):
        """The gate input is [a, b, constant, sighted]; sighted is the agent's own current-zone flag."""
        tr = gmu.GatedActor(True).trunk
        self.assertEqual(tr.gate[0].in_features, 2 * gmu.BRANCH_DIM + 2)
        self.assertEqual(tr.sighted_idx, E.O_SIGHTED)
        self.assertEqual(tr.state_dim, E.LOCAL_DIM)          # local observation only, no global state


if __name__ == "__main__":
    unittest.main()
