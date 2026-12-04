# -*- coding: utf-8 -*-
"""The eight requested arms exist, none is an alias of another, and their runtime identity (encoder sequence
module, learner, fusion, critic input) differs as declared (completion gate 1)."""
import unittest

import torch

import helpers as H
from eemarl import arms, cells
from eemarl.fusion import gmu

REQUESTED = {("allpos", "MAPPO"), ("allpos", "IPPO"), ("lstm_allpos", "MAPPO"), ("lstm_allpos", "IPPO"),
             ("gru_allpos", "MAPPO"), ("gru_allpos", "IPPO"), (None, "MAPPO"), (None, "IPPO")}
MODULES = {"allpos": {"TransformerEncoderLayer", "MultiheadAttention"}, "lstm_allpos": {"ForgetGateLSTMCell"},
           "gru_allpos": {"ChoGRUCell"}}                    # protocol 1.2's own recurrent cells


class TestArms(unittest.TestCase):
    def test_eight_requested_arms_no_aliases(self):
        self.assertEqual(len(arms.MAIN), 8)
        self.assertEqual({(a.encoder, a.learner) for a in arms.MAIN}, REQUESTED)
        self.assertEqual(len({(a.encoder, a.learner, a.fusion) for a in arms.MAIN + arms.DIAGNOSTIC}), 9)
        self.assertEqual(len({a.name for a in arms.MAIN + arms.DIAGNOSTIC}), 9)
        self.assertEqual(arms.TEMARL, "allpos_MAPPO")
        with self.assertRaises(KeyError):
            arms.get("allpos")

    def test_fusion_per_arm(self):
        for a in arms.MAIN:
            self.assertEqual(a.fusion, "gmu" if a.encoder else "gmu_no_history")
            actor = gmu.build_actor(a.fusion)
            self.assertEqual(actor.fusion, a.fusion)
            self.assertTrue(list(gmu.gate_parameters(actor)), a.name)       # every main arm has the gate
        concat = gmu.build_actor(arms.get("allpos_concat_MAPPO").fusion)
        self.assertFalse(list(gmu.gate_parameters(concat)))

    def test_encoder_runtime_identity(self):
        shas = {}
        for arch, expected in MODULES.items():
            model, rec = H.smoke_encoder(arch)
            got = set(cells.encoder_modules(model))
            self.assertTrue(expected <= got, (arch, got))
            for other, mods in MODULES.items():
                if other != arch:
                    self.assertFalse(mods & got - expected, (arch, got))
            shas[arch] = rec["checkpoint_sha256"]
        self.assertEqual(len(set(shas.values())), 3)
        self.assertEqual(cells.encoder_modules(None), [])

    def test_mappo_and_ippo_share_the_encoder_checkpoint_and_differ_in_critic(self):
        f = H.fold0()
        for enc in arms.ENCODERS:
            m, i = arms.get({"allpos": "allpos", "lstm_allpos": "lstm", "gru_allpos": "gru"}[enc] + "_MAPPO"), \
                arms.get({"allpos": "allpos", "lstm_allpos": "lstm", "gru_allpos": "gru"}[enc] + "_IPPO")
            self.assertEqual(m.encoder, i.encoder)
            from eemarl.encoders import registry
            self.assertEqual(registry.record_path(m.encoder, f["fold"], 0), registry.record_path(i.encoder,
                                                                                                f["fold"], 0))
        self.assertNotEqual(H.R.marl.critic_dim(True), H.R.marl.critic_dim(False))

    def test_architecture_records_differ_between_arms(self):
        ids = set()
        for a in arms.MAIN + arms.DIAGNOSTIC:
            model, rec = H.smoke_encoder(a.encoder) if a.encoder else (None, None)
            actor = gmu.build_actor(a.fusion)
            arch = cells.architecture(a, model, rec, actor, H.R.marl.critic_dim(a.centralised), H.fold0(), 0, 1,
                                      1, {})
            ids.add((tuple(arch["encoder_sequence_modules"]), arch["encoder_checkpoint_sha256"],
                     arch["learner_class"], arch["fusion_mode"], arch["critic_input_dim"]))
        self.assertEqual(len(ids), 9)

    def test_nohistory_receives_zero_history(self):
        bank = H.R.marl.HistoryBank(None, H.R.data.W, h_zero=True)
        spec = H.specs(H.P.runs(H.fold0(), "val"), H.R.VAL_SEED, 1)[0]
        self.assertEqual(float(abs(bank.table(spec)).sum()), 0.0)
        actor = gmu.build_actor("gmu_no_history")
        x = torch.randn(5, 97)
        a = actor(x, torch.zeros(5, 64))
        b = actor(x, torch.randn(5, 64))
        torch.testing.assert_close(a, b)                                 # h cannot enter even if given


if __name__ == "__main__":
    unittest.main()
