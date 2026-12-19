# -*- coding: utf-8 -*-
"""Tests of Stage 0 (arbitration diagnosis). Deterministic fixtures, temporary folders only.

Run:  python diagnose.py selftest        or        python -m unittest test_stage0 -v   (from this folder)
History tests use concurrent_training's small SMOKE encoder for S2 seed 0 (cached in v.1's git-ignored
results_standalone/smoke/concurrent_training/); production uses the adopted encoders.

Hand examples: technique 78 scores 0.9 for decoy_environment (2, high) and 0.05 for null (0); technique 64 scores
0.9 for decoy_credential (3, a lure). Engagement draw 0.5 -> engaged by a 0.9 response, not by null. Zones 1-4 are
defended by agents 0-3. Every other uniform is 0.999 (no exposure; the wire picks the last open partner).
"""
from __future__ import annotations

import contextlib
import copy
import io
import json
import shutil
import sys
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import numpy as np  # noqa: E402

import arbitration as AR  # noqa: E402
import stage0_cell as SC  # noqa: E402
import stage0_analysis as SA  # noqa: E402
import diagnose  # noqa: E402
import adapter as AD  # noqa: E402
import actor as AC  # noqa: E402
import bundles as B  # noqa: E402
import evaluate as EV  # noqa: E402
import pilot as CTP  # noqa: E402  (concurrent_training's CLI: smoke encoder helper only)
from eemarl import device as DEV  # noqa: E402
from eemarl.encoders import registry  # noqa: E402

C, S, E, CL = AR.C, AR.S, AR.E, SC.CL
DEV.configure("cpu", 1)
CFG, _ = C.cells.config()
HI, LURE = 78, 64
SET = SC.SETTING
_ENC = {}


def smoke_encoder():
    if "m" not in _ENC:
        root = CTP.ensure_smoke_encoder("S2", 0)
        _ENC["root"] = root
        _ENC["m"], _ = registry.load("allpos", CL.pilot_fold("S2"), 0, "cpu", out_root=root)
    return _ENC["m"], _ENC["root"]


def final_bundles(seed=0):
    return CL.final_bundles(CL.pilot_fold("S2"), seed, 1)


def spec(run_id, positions, goal, target, tech=None, engage=0.5, p1=True):
    n = len(positions)
    U = np.full((E.N_U, n), 0.999)
    U[E.U_ENGAGE] = engage
    return E.EpisodeSpec(run_id=run_id, scenario="hand", commands=tuple((x,) for x in (tech or [HI] * n)), u=U,
                         entry=0, target=target, goal_mask=np.zeros(E.NT, bool),
                         positions=np.asarray(positions, np.int64), goal_cmd=np.asarray(goal, bool), p1=p1)


def drive(rule, specs, props, cfg=CFG, before=None):
    """DiagAdapter on a hand bundle with fixed proposals per tick. Returns (adapter, infos, (granted, denied))."""
    b = B.Bundle(tuple(specs), tuple([0] * len(specs)), {"hand": [s.run_id for s in specs]})
    ad = AR.DiagAdapter(cfg, rule=rule).reset(b)
    if before:
        before(ad.env)
    infos, fb = [], []
    while not ad.done:
        _, _, info, _ = ad.step(np.asarray(props[ad.env.T], np.int64))
        infos.append(info)
        fb.append((ad.granted.tolist(), ad.denied.tolist()))
    return ad, infos, fb


def inputs(ad):
    return (ad.local, ad.h, ad.mask, ad.sighted, ad.recent, ad.glob, ad.critic_input(True), ad.critic_input(False))


def sighted_high(ad):
    return np.where(ad.local[:, AD.L_SIGHTED] > 0, 2, 0).astype(np.int64)


def objectives(ad):
    return [bool(s.objective) for s in ad.env.streams]


class Tmp(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="stage0_test_"))

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)


# ── the normal rule is the pilot 0.1 world ──────────────────────────────────────────────────────────────

class TestNormal(unittest.TestCase):
    def test_normal_rule_is_the_simulator_tick_by_tick(self):
        """Same proposals: DiagAdapter(normal) and pilot 0.1's Adapter give identical info, rewards, observations,
        critic inputs, counters and rows, in the primary and a sensitivity setting."""
        rng = np.random.default_rng(1)
        choices = np.array([0, 1, 2, 3, 4, 5, 2, 5, 3])
        for setting in (SET, "K2_dead0.4"):
            cr = S.SETTINGS[setting]
            for b in final_bundles()[:24]:
                ref = AD.Adapter(CFG, cr).reset(b)
                new = AR.DiagAdapter(CFG, cr, rule="normal").reset(b)
                while not ref.done:
                    for x, y in zip(inputs(ref), inputs(new)):
                        np.testing.assert_array_equal(x, y)
                    a = rng.choice(choices, 4).astype(np.int64)
                    self.assertEqual(ref.step(a), new.step(a))
                self.assertTrue(new.done)
                self.assertEqual(ref.env.st, new.env.st)
                self.assertEqual(ref.row(), new.row())
                self.assertEqual(new.env.changed_decisions, 0)
                self.assertTrue(all(t[4] == 0 for t in new.trace()["ticks"]))

    def test_diag_evaluate_equals_evaluate_under_the_normal_rule(self):
        """The Stage 0 replay path (diag_evaluate) gives pilot 0.1's evaluate rows: history actor + bank, and a
        policy, in default and small batches."""
        model, _ = smoke_encoder()
        actor = AC.TwoStreamGatedActor(True)
        actor.configure_reliability(model)
        bank = C.M.HistoryBank(model, C.cells.data.W, "cpu")
        fb = final_bundles()
        for batch in (EV.BATCH, 7):
            ref = EV.evaluate(actor, fb, bank, CFG, S.PRIMARY_RULES, "cpu", setting=SET, batch=batch)
            rows, traces = AR.diag_evaluate(actor, fb, bank, CFG, S.PRIMARY_RULES, "cpu", setting=SET,
                                            batch=batch, rule="normal", cell_seed=0)
            self.assertEqual(rows, ref)
            self.assertEqual([t["key"] for t in traces], [b.key for b in fb])
        ref = EV.evaluate(None, fb, None, CFG, policy=sighted_high, setting=SET)
        rows, _ = AR.diag_evaluate(None, fb, None, CFG, policy=sighted_high, setting=SET)
        self.assertEqual(rows, ref)


# ── goal-threatening commands ───────────────────────────────────────────────────────────────────────────

class TestThreat(unittest.TestCase):
    def test_threat_definition_matches_simulator_progress(self):
        """On every command of 51 real bundles x 3 rules x 2 settings with random proposals, DiagAdapter checks
        'progress grows iff goal-threatening and not engaged' and the predicted zone (it raises otherwise)."""
        for setting in (SET, "K1_dead0.4"):
            for rule in AR.RULES:
                rng = np.random.default_rng(7)
                rows, traces = AR.diag_evaluate(None, final_bundles(), None, CFG, S.SETTINGS[setting],
                                                policy=lambda ad: rng.choice([0, 2, 3, 4, 5], 4).astype(np.int64),
                                                setting=setting, rule=rule, cell_seed=1)
                self.assertIsNone(CL.check_rows(rows, [b.key for b in final_bundles()], setting,
                                                final_bundles(), CFG.goal_steps))
                d = AR.classify(traces)
                self.assertGreater(d["counts"]["lost"], 0)
                self.assertGreater(sum(d["events"].values()), d["counts"]["lost"])
                self.assertEqual(sum(d["lost_pathways"].values()), d["counts"]["lost"])

    def test_target_without_goal_flag_and_redirects(self):
        # (a) target zone, goal flag false, not engaged: not threatening, no progress, protected
        ad, _, _ = drive("normal", [spec("G", [2], [False], target=2, engage=0.999)], [[0, 0, 0, 0]])
        c = ad.trace()["cmds"][0]
        self.assertEqual((c[AR.COL["threat"]], c[AR.COL["progress_after"]]), (0, 0))
        self.assertEqual(objectives(ad), [False])
        props = [[3, 2, 0, 0], [0, 0, 0, 0]]          # agent 0 lures, agent 1 (zone 2) is the partner
        # (b) the goal command's recorded zone is the target, but the lure redirects it to zone 2: not threatening
        ad, _, _ = drive("normal", [spec("L", [1, 3], [False, True], target=3, tech=[LURE, HI],
                                         engage=[0.5, 0.999])], props)
        c = ad.trace()["cmds"][1]
        self.assertEqual((c[AR.COL["nz"]], c[AR.COL["followed"]], c[AR.COL["threat"]], c[AR.COL["progress_after"]]),
                         (2, 1, 0, 0))
        self.assertEqual(objectives(ad), [False])
        # (c) the recorded zone is not the target, but the redirect moves the goal command INTO the target
        ad, _, _ = drive("normal", [spec("L2", [1, 3], [False, True], target=2, tech=[LURE, HI],
                                         engage=[0.5, 0.999])], props)
        c = ad.trace()["cmds"][1]
        self.assertEqual((c[AR.COL["nz"]], c[AR.COL["threat"]], c[AR.COL["progress_after"]]), (2, 1, 1))
        self.assertEqual(objectives(ad), [True])


# ── goal-priority hand examples ─────────────────────────────────────────────────────────────────────────

class TestGoalPriority(unittest.TestCase):
    def test_goal_priority_two_requests_and_denial_feedback(self):
        a_ = spec("A", [2], [True], target=2)          # zone 2 (agent 1): goal-threatening
        b_ = spec("B", [1], [False], target=4)         # zone 1 (agent 0): not threatening
        ad, infos, fb = drive("normal", [a_, b_], [[2, 2, 0, 0]])
        self.assertEqual((infos[0]["proposed"], infos[0]["executed"], infos[0]["denied"]),
                         ([2, 2, 0, 0], [2, 0, 0, 0], 1))
        self.assertEqual(fb[0], ([1, 0, 0, 0], [0, 1, 0, 0]))
        self.assertEqual(objectives(ad), [True, False])
        d = AR.classify([ad.trace()])
        self.assertEqual((d["events"]["D_fail"], d["lost_pathways"]["D_fail"]), (1, 1))
        self.assertEqual(d["slot_denial_associated_loss_share"], 1.0)
        ad, infos, fb = drive("goal_priority", [a_, b_], [[2, 2, 0, 0]])
        self.assertEqual((infos[0]["proposed"], infos[0]["executed"], infos[0]["denied"]),
                         ([2, 2, 0, 0], [0, 2, 0, 0], 1))
        self.assertEqual(fb[0], ([0, 1, 0, 0], [1, 0, 0, 0]))   # the denial feedback follows the original request
        self.assertEqual((ad.env.st["high_requests"], ad.env.st["denied_requests"]), (2, 1))
        self.assertEqual(objectives(ad), [False, False])
        self.assertEqual(ad.env.changed_decisions, 1)
        d = AR.classify([ad.trace()])
        self.assertEqual((d["events"]["G_success"], d["counts"]["lost"]), (1, 0))
        self.assertIsNone(d["slot_denial_associated_loss_share"])
        ad, infos, _ = drive("random", [a_, b_], [[2, 2, 0, 0]])
        self.assertIn(infos[0]["executed"], ([2, 0, 0, 0], [0, 2, 0, 0]))

    def test_goal_priority_same_zone_and_zone_without_stream(self):
        a_ = spec("A", [2], [True], target=2)          # both streams in zone 2 (agent 1); A threatens
        b_ = spec("B", [2], [False], target=4)
        props = [[2, 2, 0, 0]]                          # agent 0 (zone 1, no stream) also requests
        ad, infos, _ = drive("normal", [a_, b_], props)
        self.assertEqual(infos[0]["executed"], [2, 0, 0, 0])
        self.assertEqual(ad.trace()["ticks"][0][5], [4, -1, -1, -1])     # high used with no command
        self.assertEqual(objectives(ad), [True, False])

        def scores(env):
            self.assertEqual(env.zone_scores(), {1: (1, 0)})              # same-zone streams count once
        ad, infos, _ = drive("goal_priority", [a_, b_], props, before=scores)
        self.assertEqual(infos[0]["executed"], [0, 2, 0, 0])
        self.assertEqual(ad.trace()["ticks"][0][5], [-1, 0, -1, -1])     # used at a goal-threatening command
        self.assertEqual([r["engaged"] for r in infos[0]["streams"]], [True, True])
        self.assertEqual(objectives(ad), [False, False])

    def test_goal_priority_partner_only_request_ranks_last(self):
        lure = spec("L", [1, 1], [False, False], target=4, tech=[LURE, HI])   # zone 1 (agent 0) lures
        a_ = spec("A", [3], [True], target=3)                                  # zone 3 (agent 2) threatens
        props = [[3, 2, 2, 0], [0, 0, 0, 0]]          # agent 1 (zone 2, no command) requests high as a partner
        ad, infos, _ = drive("normal", [lure, a_], props)
        self.assertEqual(infos[0]["executed"], [3, 2, 0, 0])
        self.assertEqual(ad.trace()["ticks"][0][5], [-1, 3, -1, -1])     # partner-only use
        self.assertEqual(infos[0]["streams"][0]["wired"], 2)
        self.assertEqual(objectives(ad), [False, True])
        ad, infos, _ = drive("goal_priority", [lure, a_], props)
        self.assertEqual(infos[0]["executed"], [3, 0, 2, 0])
        self.assertEqual(ad.trace()["ticks"][0][5], [-1, -1, 0, -1])
        self.assertEqual(infos[0]["streams"][0]["wired"], 3)              # the threat zone became the partner
        t1 = [c for c in ad.trace()["cmds"] if c[AR.COL["slot"]] == 0 and c[AR.COL["t"]] == 1][0]
        self.assertEqual((t1[AR.COL["nz"]], t1[AR.COL["followed"]]), (3, 1))
        self.assertEqual(objectives(ad), [False, False])

    def test_goal_priority_ignores_exposure_as_declared(self):
        a_ = spec("A", [2], [True], target=2)
        b_ = spec("B", [1], [False], target=4)
        ad, infos, _ = drive("goal_priority", [a_, b_], [[2, 2, 0, 0]],
                             before=lambda env: setattr(env.streams[0], "burned", True))
        self.assertEqual(infos[0]["executed"], [0, 2, 0, 0])               # the exposed stream still ranks first
        self.assertEqual(objectives(ad), [True, False])
        d = AR.classify([ad.trace()])
        self.assertEqual((d["events"]["X"], d["lost_pathways"]["X"], d["slot_denial_associated_loss_share"]),
                         (1, 1, 0.0))

    def test_goal_priority_ties_follow_rotating_order(self):
        a_ = spec("A", [1, 1], [False, True], target=1)
        b_ = spec("B", [2, 2], [False, True], target=2)
        props = [[2, 2, 0, 0], [2, 2, 0, 0]]
        ref, ri, _ = drive("normal", [a_, b_], props)
        new, ni, _ = drive("goal_priority", [a_, b_], props)
        self.assertEqual([i["executed"] for i in ri], [[2, 0, 0, 0], [0, 2, 0, 0]])   # T=0 agent 0, T=1 agent 1
        self.assertEqual(ri, ni)
        self.assertEqual(new.env.changed_decisions, 0)

    def test_goal_priority_counter_example_lowers_protection(self):
        """goal_steps 2. A (zone 2) has progress 1 and cannot be engaged; B (zone 1) has progress 0 and is
        engaged by high at its first command only. Normal protects B; goal priority gives the slot to A first and
        loses both. So goal priority is not a bound."""
        cfg2 = replace(CFG, goal_steps=2)
        a_ = spec("A", [2, 2], [True, True], target=2, engage=0.999)
        b_ = spec("B", [1, 1], [True, True], target=1, engage=[0.5, 0.999])
        props = [[2, 2, 0, 0], [2, 2, 0, 0]]

        def setup(env):
            env.streams[0].progress = 1
        ref, ri, _ = drive("normal", [a_, b_], props, cfg2, setup)
        new, ni, _ = drive("goal_priority", [a_, b_], props, cfg2, setup)
        self.assertEqual([i["executed"] for i in ri], [[2, 0, 0, 0], [0, 2, 0, 0]])
        self.assertEqual([i["executed"] for i in ni], [[0, 2, 0, 0], [2, 0, 0, 0]])
        self.assertEqual(objectives(ref), [True, False])                   # P1 1/2
        self.assertEqual(objectives(new), [True, True])                    # P1 0/2


# ── rules change only the slot ──────────────────────────────────────────────────────────────────────────

class TestRules(unittest.TestCase):
    def test_only_the_slot_changes(self):
        for setting in (SET, "K2_dead0"):
            k = S.SETTINGS[setting].k
            for rule in AR.RULES[1:]:
                rng = np.random.default_rng(3)
                changed = 0
                fb = final_bundles()
                for b in fb[:30]:
                    ad = AR.DiagAdapter(CFG, S.SETTINGS[setting], rule=rule, cell_seed=2).reset(b)
                    while not ad.done:
                        a = rng.choice([0, 2, 5, 3, 2, 5], 4).astype(np.int64)
                        _, _, info, _ = ad.step(a)
                        prop, exe = np.array(info["proposed"]), np.array(info["executed"])
                        req, hi = np.isin(prop, list(S.HIGH)), np.isin(exe, list(S.HIGH))
                        np.testing.assert_array_equal(prop, a)
                        self.assertTrue(((exe == prop) | (req & (exe == 0))).all())
                        self.assertEqual(int(hi.sum()), min(k, int(req.sum())))
                        if req.sum() <= k:
                            np.testing.assert_array_equal(exe, prop)
                        np.testing.assert_array_equal(ad.granted, (req & hi).astype(np.float32))
                        np.testing.assert_array_equal(ad.denied, (req & ~hi).astype(np.float32))
                    changed += ad.env.changed_decisions
                    self.assertIsNone(CL.check_rows([json.loads(json.dumps(ad.row({"setting": setting})))],
                                                    [b.key], setting))
                self.assertGreater(changed, 0)

    def test_random_rule_is_independent_of_batch_and_order(self):
        fb = final_bundles()
        run = lambda bundles, batch, seed: AR.diag_evaluate(None, bundles, None, CFG, policy=sighted_high,
                                                            setting=SET, batch=batch, rule="random", cell_seed=seed)
        r1, t1 = run(fb, 128, 3)
        r2, t2 = run(fb, 5, 3)
        r3, t3 = run(fb[::-1], 17, 3)
        self.assertEqual(t1, t2)
        self.assertEqual(t1, t3[::-1])
        self.assertEqual(r1, r3[::-1])
        _, t4 = run(fb, 128, 4)
        self.assertNotEqual(t1, t4)
        winners = [next(i for i in range(4) if x[3][i] in S.HIGH) for tr in t1 for x in tr["ticks"]
                   if sum(p in S.HIGH for p in x[1]) >= 2]
        self.assertGreater(len(set(winners)), 1)
        self.assertGreater(sum(tr["changed_decisions"] for tr in t1), 0)


# ── classification, gate, replay ────────────────────────────────────────────────────────────────────────

def cmd(slot, t, threat=1, ag=0, req=0, granted=0, engaged=0, burned=0, pb=0, wired=-1, followed=0, cb=0, de=0):
    row = dict.fromkeys(AR.CMD_COLUMNS, 0)
    row.update(slot=slot, T=t, t=t, nz=1, ag=ag, threat=threat, req=req, granted=granted, prop=2 if req else 0,
               d=2 if granted else 0, engaged=engaged, burned_before=burned, progress_before=pb,
               progress_after=pb + int(bool(threat) and not engaged), followed=followed, wired=wired,
               capacity_block=cb, dead_end=de)
    return [row[c] for c in AR.CMD_COLUMNS]


def stream(slot, progress, p1=1, gs=1):
    return {"slot": slot, "run": f"r{slot}", "p1": p1, "objective": int(progress >= gs), "progress": progress,
            "horizon": 5}


def trace(streams, cmds, gs=1, ticks=(), changed=0):
    return {"key": {"i": len(cmds)}, "rule": "normal", "goal_steps": gs, "streams": streams,
            "changed_decisions": changed, "cmds": cmds, "ticks": list(ticks)}


class TestAnalysis(Tmp):
    def test_classification_known_answers(self):
        t1 = trace([stream(0, 1), stream(1, 0)],
                   [cmd(0, 0, threat=0), cmd(0, 1, req=1),                                  # lost via D_fail
                    cmd(1, 0, req=1, engaged=1), cmd(1, 1, engaged=1), cmd(1, 2, threat=0, wired=2)],
                   ticks=[[0, [2, 2, 0, 0], [2, 0, 0, 0], [2, 0, 0, 0], 0, [0, -1, -1, -1]],
                          [1, [2, 5, 0, 0], [2, 0, 0, 0], [0, 5, 0, 0], 1, [-1, 3, -1, -1]]], changed=1)
        t2 = trace([stream(0, 1), stream(1, 1, p1=0)], [cmd(0, 0, burned=1), cmd(1, 0)])      # X; ineligible
        t3 = trace([stream(0, 1), stream(1, 1)], [cmd(0, 0, ag=-1), cmd(1, 0, req=1, granted=1, de=1)])  # U; G_fail
        t4 = trace([stream(0, 2, gs=2), stream(1, 0, gs=2)],
                   [cmd(0, 0, req=1), cmd(0, 1, pb=1), cmd(1, 0, req=1, granted=1, engaged=1)], gs=2)  # multiple
        d = AR.classify([t1, t2, t3, t4])
        n = d["counts"]
        self.assertEqual((n["bundles"], n["streams"], n["eligible"], n["lost"], n["lost_with_D_fail"]), (4, 8, 7, 5, 2))
        self.assertEqual(d["events"], {"D_fail": 2, "D_success": 1, "N_fail": 1, "N_success": 1, "G_fail": 1,
                                       "G_success": 1, "X": 1, "U": 1})
        self.assertEqual(d["lost_pathways"], {"D_fail": 1, "N_fail": 0, "G_fail": 1, "X": 1, "U": 1, "multiple": 1})
        self.assertEqual((n["partner_event_streams"], n["partner_failure_streams"], n["lost_partner_failure"],
                          n["lost_partner_event"], n["eligible_with_threat"]), (1, 1, 1, 0, 7))
        self.assertEqual((n["ticks"], n["high_requests"], n["denials"], n["executed_high"], n["changed_decisions"],
                          n["bundles_with_changes"]), (2, 4, 2, 2, 1, 1))
        self.assertEqual((d["slot_use"]["threat"], d["slot_use"]["partner_only"]), (1, 1))
        self.assertAlmostEqual(d["slot_denial_associated_loss_share"], 0.4)
        self.assertIsNone(AR.classify([trace([stream(0, 0)], [cmd(0, 0, engaged=1)])])
                          ["slot_denial_associated_loss_share"])
        with self.assertRaises(ValueError):                    # progress record disagrees with the commands
            AR.classify([trace([stream(0, 1)], [cmd(0, 0, engaged=1)])])

    def test_gate_known_answers(self):
        crit = json.loads((HERE / "STAGE0_CRITERIA.json").read_text(encoding="utf-8"))
        g = crit["gate"]
        folds, seeds = SC.FOLDS, SC.SEEDS

        def cells(gain, shares):
            out = {}
            for f in folds:
                for s in seeds:
                    out["allpos_MAPPO", f, s] = {"rules": {
                        "normal": {"summary": {"P1": {"value": 0.2}},
                                   "diagnosis": {"slot_denial_associated_loss_share": shares[f][s]}},
                        "goal_priority": {"summary": {"P1": {"value": 0.2 + gain[f]}}}}}
            return out
        flat = lambda v: {f: [v] * 5 for f in folds}
        x = SA.gate_numbers(cells({"S2": 0.04, "S3": 0.05, "S6": 0.06}, flat(0.1)), "allpos_MAPPO", folds, seeds, g)
        self.assertTrue(x["criterion_1"]["met"])
        self.assertFalse(x["criterion_2"]["met"])
        self.assertTrue(SA.decide(x).startswith("CONTINUE"))
        shares = {"S2": [0.25] * 5, "S3": [None] * 5, "S6": [0.3, 0.2, 0.2, 0.1, 0.2]}
        x = SA.gate_numbers(cells({"S2": 0.1, "S3": 0.05, "S6": -0.01}, shares), "allpos_MAPPO", folds, seeds, g)
        self.assertFalse(x["criterion_1"]["met"])                # mean +0.047 but one fold mean is negative
        self.assertAlmostEqual(x["criterion_2"]["mean_of_fold_means"], 0.225)
        self.assertEqual((x["criterion_2"]["na_folds"], x["criterion_2"]["na_cells"]), (["S3"], 5))
        self.assertTrue(SA.decide(x).startswith("CONTINUE"))
        x = SA.gate_numbers(cells({"S2": 0.01, "S3": 0.01, "S6": 0.01}, flat(None)), "allpos_MAPPO", folds, seeds, g)
        self.assertIsNone(x["criterion_2"]["mean_of_fold_means"])
        self.assertFalse(x["criterion_1"]["met"] or x["criterion_2"]["met"])
        self.assertTrue(SA.decide(x).startswith("STOP"))
        x = SA.gate_numbers(cells({"S2": 0.02, "S3": 0.02, "S6": 0.02}, flat(0.19)), "allpos_MAPPO", folds, seeds, g)
        self.assertTrue(SA.decide(x).startswith("STOP"))

    def test_replay_comparison(self):
        rows = EV.evaluate(None, final_bundles(), None, CFG, policy=sighted_high, setting=SET)
        saved = json.loads(json.dumps(C.paths._clean(rows)))
        self.assertTrue(SC.compare_rows(rows, saved)["equal"])
        bad = copy.deepcopy(saved)
        bad[9]["streams"][1]["dwell"] += 1.0
        r = SC.compare_rows(rows, bad)
        self.assertFalse(r["equal"])
        self.assertIn("bundle 9", r["first_difference"])
        self.assertFalse(SC.compare_rows(rows, saved[:-1])["equal"])


# ── end to end ──────────────────────────────────────────────────────────────────────────────────────────

def tiny_design(enc_root):
    return CL.design_of({"budget": 300, "hp": dict(CL.TINY_HP), "select_repeats": 1, "final_repeats": 1,
                         "enc_root": str(enc_root)})


@contextlib.contextmanager
def quiet():
    out = io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
        yield out


class TestEndToEnd(Tmp):
    def test_end_to_end_tiny_cells_run_summary_verify(self):
        _, enc_root = smoke_encoder()
        design = tiny_design(enc_root)
        ctrl, root = self.tmp / "ctrl", self.tmp / "stage0"
        DEV.configure("cpu", diagnose.threads())
        for arm in SC.ARMS:
            CL.run_cell(arm, "S2", 0, "cpu", ctrl, design)
        dev = ["--ctrl-root", str(ctrl), "--tiny", "--budget", "300", "--select-repeats", "1", "--final-repeats", "1",
               "--enc-root", str(enc_root), "--folds", "S2", "--seeds", "0"]
        with quiet():
            self.assertEqual(diagnose.main(["run", "--root", str(root), *dev, "--workers", "2"]), 0)
        stack = SC.locked_stack(root)
        for arm in SC.ARMS:
            s0 = C.paths.read_json(SC.cell_dir(arm, "S2", 0, root) / "stage0.json")
            self.assertTrue(s0["replay"]["equal"], s0["replay"])
            self.assertEqual(SC.cell_status(arm, "S2", 0, root, ctrl, design, stack), "complete")
        with quiet():
            self.assertEqual(diagnose.main(["summary", "--root", str(root), *dev]), 0)
            self.assertEqual(diagnose.main(["verify", "--root", str(root), *dev]), 0)
        s = C.paths.read_json(root / "stage0_summary.json")
        self.assertTrue(s["decision"].startswith(("CONTINUE", "STOP")), s["decision"])
        self.assertEqual(s["replay"]["equal"], 2)
        self.assertIn("Decision:", (root / "STAGE0_SUMMARY.md").read_text(encoding="utf-8"))
        with quiet() as out:                                   # resume: complete cells are skipped
            self.assertEqual(diagnose.main(["run", "--root", str(root), *dev]), 0)
        self.assertEqual(out.getvalue().count("skip (complete)"), 2)
        # tampering with a Stage 0 file is caught
        f = SC.cell_dir("allpos_MAPPO", "S2", 0, root) / "rows_goal_priority.json.gz"
        rows = CL.read_rows(f)
        rows[0]["ticks"] += 1
        CL.write_rows(f, rows)
        self.assertIn("rows_goal_priority missing or changed",
                      SC.cell_status("allpos_MAPPO", "S2", 0, root, ctrl, design, stack))
        with quiet():
            self.assertEqual(diagnose.main(["verify", "--root", str(root), *dev]), 1)
        # criteria changed after the lock; production folder with development options
        crit = self.tmp / "crit.json"
        c = json.loads(diagnose.CRITERIA.read_text(encoding="utf-8"))
        c["gate"]["criterion_2"]["at_least"] = 0.1
        crit.write_text(json.dumps(c), encoding="utf-8")
        with patch.object(diagnose, "CRITERIA", crit), quiet(), self.assertRaises(SystemExit):
            diagnose.main(["run", "--root", str(root), *dev])
        for argv in (["run", "--tiny"], ["plan", "--ctrl-root", str(ctrl)], ["summary", "--folds", "S2"]):
            with quiet(), self.assertRaises(SystemExit):
                diagnose.main(argv)
        # controls made on another stack: refused before anything is written
        other = self.tmp / "ctrl_other_stack"
        shutil.copytree(ctrl, other)
        C.paths.write_json(other / "RUN_STACK.json", {"stack": dict(stack, device="cuda", gpu="other")})
        root3 = self.tmp / "stage0_other_stack"
        dev3 = [x if x != str(ctrl) else str(other) for x in dev]
        with quiet(), self.assertRaises(SystemExit):
            diagnose.main(["run", "--root", str(root3), *dev3])
        self.assertFalse(root3.exists())
        # a normal replay that does not reproduce the saved rows withholds every comparison
        root2 = self.tmp / "stage0_mismatch"
        saved = SC.saved_control_rows("allpos_MAPPO", "S2", 0, ctrl)
        saved[0]["streams"][0]["dwell"] += 1.0
        with patch.object(SC, "saved_control_rows", lambda *a, **k: copy.deepcopy(saved)), quiet():
            self.assertEqual(diagnose.main(["run", "--root", str(root2), *dev]), 0)
            self.assertEqual(diagnose.main(["summary", "--root", str(root2), *dev]), 1)
            s2 = C.paths.read_json(root2 / "stage0_summary.json")
            self.assertTrue(s2["decision"].startswith("WITHHELD"))
            self.assertNotIn("gate", s2)
            self.assertEqual(diagnose.main(["verify", "--root", str(root2), *dev]), 1)


if __name__ == "__main__":
    unittest.main()
