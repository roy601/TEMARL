# -*- coding: utf-8 -*-
"""Checks of the CasinoLimit transfer. Run all: `python cltransfer.py selftest` (or one: `python test_cltransfer.py
<name>`). The deal and bundle tests compare run ids and keys; the played tests use training or select runs (the
end-to-end test runs in the smoke sandbox, where the tiny 'held-out' bundles are select bundles). Only the leakage
check plays held-out runs, with tiny barely trained actors in a temporary folder, and it compares hashes only."""
from __future__ import annotations

import ct_core as K  # noqa: E402  first: the CasinoLimit wiring

import ast  # noqa: E402
import collections  # noqa: E402
import difflib  # noqa: E402
import shutil  # noqa: E402
import sys  # noqa: E402
import time  # noqa: E402

import numpy as np  # noqa: E402

import ct_bundles as B  # noqa: E402
import ct_folds as F  # noqa: E402

CS, CF, TC, TT, MC, X, paths = K.CS, K.CF, K.TC, K.TT, K.MC, K.X, K.paths
CW, cells = sys.modules["cl_world"], CS.cells
CFG, _ = cells.config()
SMOKE = paths.RESULTS / "casinolimit_transfer_smoke"
ENC = SMOKE / "enc_tests"
TMP = SMOKE / "tests"
TINY = {"budget": 192, "hp_test": TC.TINY_HP, "select_bundles": 4, "score_bundles": 8, "enc_home": str(ENC)}


def tmp(name):
    p = TMP / name
    shutil.rmtree(p, ignore_errors=True)
    return p


def smoke_encoders(folds=("CL1",), seeds=(0, 1)):
    """Real but barely trained encoders (their records say SMOKE ONLY), shared by the checks."""
    from pool import single_writer
    for f in folds:
        for s in seeds:
            for _ in range(600):
                try:
                    with single_writer(ENC / "locks" / f"{f}_{s}.lock"):
                        X.ensure(f, s, "cpu", str(ENC), max_updates=64)
                    break
                except RuntimeError as ex:
                    if "Another training process" not in str(ex):
                        raise
                    time.sleep(0.2)
    return X.load(folds[0], seeds[0], "cpu", str(ENC))


# ── wiring ──────────────────────────────────────────────────────────────────────────────────────────────────
def test_wiring_and_widths():
    from mf_adapter import CENTRAL_CRITIC_DIM, LOCAL_CRITIC_DIM
    assert CS.check()
    assert (CS.AD.LOCAL2_DIM, CS.AD.SLOT_DIM, CS.AD.GLOBAL2_DIM, LOCAL_CRITIC_DIM, CENTRAL_CRITIC_DIM) == (90, 82, 277,
                                                                                                         288, 565)
    assert cells.MAX_STEPS == 512 and CS.E.NT == 66 and CS.E.N_POS == 5
    assert sys.modules["mf_folds"] is F and sys.modules["mf_bundles"] is B
    # the layout formulas: every CAM-LDS width minus 16 techniques (NT 82 -> 66) per technique block
    cam = {"local": 106, "slot": 99, "global": 329}
    assert cam["local"] - CS.WIDTHS["local"] == 16 and cam["slot"] - CS.WIDTHS["slot"] == 17


def test_ports_change_only_the_declared_lines():
    for f, (sha, subs) in CS.PORTS.items():
        frozen = (CS.TSDIR / f).read_bytes().replace(b"\r\n", b"\n").decode("utf-8")
        assert CS.sha_lf(CS.TSDIR / f) == sha, f
        ported = CS.port_source(f)
        diff = [d for d in difflib.ndiff(frozen.splitlines(), ported.splitlines()) if d[:2] in ("- ", "+ ")]
        want = []
        for old, new in subs:
            line = next(x for x in frozen.splitlines() if old in x)
            want += ["- " + line, "+ " + line.replace(old, new)]
        assert diff == want, (f, diff)
        assert sys.modules[f[:-3]].CASINOLIMIT_PORT == subs


def test_runtime_constants_equal_run_d1():
    """ENCODER_BUDGET and PRIMARY_REWARD are read from D1.0's run_d1.py source (importing it would load CAM-LDS)."""
    for p in (CS.REPO / "camlds_real_full_arch" / "run_d1.py", CS.V1 / "camlds_real_full_arch" / "run_d1.py"):
        tree = ast.parse(p.read_text(encoding="utf-8"))
        val = {t.id: ast.literal_eval(n.value) for n in tree.body if isinstance(n, ast.Assign) for t in n.targets
               if isinstance(t, ast.Name) and t.id in ("ENCODER_BUDGET", "PRIMARY_REWARD", "VAL_SEED", "TEST_SEED")}
        assert val["ENCODER_BUDGET"] == CS.ENCODER_BUDGET == CS.RUNTIME.ENCODER_BUDGET, p
        assert val["PRIMARY_REWARD"] == CS.PRIMARY_REWARD, p
    cfg, order = CS.RUNTIME.setting()
    assert cfg.reward == "proposal" and order == "frozen" and cfg == CFG
    assert [(m["target"], m["p1"]) for m in CW.META.values()] == [(-1, False)]


def test_code_identity_covers_every_file():
    ident = K.code_sha()
    assert set(CS.NUMERICAL_FILES) == {p.name for p in CS.HERE.glob("ct_*.py")}
    d = K.design_of()
    assert d["casinolimit"] == {"version": CS.VERSION, "code": ident} and d["enc_home"] == TC.ENCODERS
    assert K.design_of(TINY)["casinolimit"]["code"] == ident and K.design_of(TINY)["budget"] == 192


# ── folds ───────────────────────────────────────────────────────────────────────────────────────────────────
def test_folds_are_cl10s_split():
    runs = F.all_runs()
    usable = set(F.groups()[F.GROUP])
    assert len(runs) == 114 and usable == {r for r in runs if len(runs[r]["commands"]) >= 5}
    seen = collections.Counter()
    for k, fid in enumerate(F.FOLDS):
        src = F.source_folds()[F.SOURCE[k]]
        p = F.parts(k)
        assert set(p) == {"train", "select", "eval"} and all(set(v) == {F.GROUP} for v in p.values())
        tr, se, ev = (set(p[s][F.GROUP]) for s in ("train", "select", "eval"))
        assert tr == set(src["train_runs"]) & usable and se == set(src["val_runs"]) & usable
        assert ev == set(src["test_runs"]) & usable and not (tr & se or tr & ev or se & ev)
        assert tr | se | ev == usable
        nxt = F.source_folds()[F.SOURCE[(k + 1) % 5]]
        assert set(src["val_runs"]) == set(nxt["test_runs"])            # selects on F(k+1), as multifront
        seen.update(ev)
        enc = F.encoder_fold(fid)
        assert not set(enc["train_runs"]) & ev and not set(enc["val_runs"]) & ev and enc["test_runs"] == []
        assert set(enc["val_runs"]) == se and set(enc["train_runs"]) == tr | (set(runs) - usable)
        assert {s["run"] for s in enc["_steps"]} <= set(enc["train_runs"]) | se
    assert set(seen) == usable and set(seen.values()) == {1}            # every attacker evaluated exactly once


# ── bundles ─────────────────────────────────────────────────────────────────────────────────────────────────
def test_deal_is_balanced_deterministic_and_prefix_stable():
    for fid in F.FOLDS:
        k = F.fold_index(fid)
        for split in ("select", "eval"):
            ids = set(F.parts(k)[split][F.GROUP])
            d = B.deal(split, fid)
            assert len(d) == B.DEAL_LENGTH
            assert all(len(set(t)) == 3 and set(t) <= ids for t, _, _ in d)
            n = len(ids)
            cnt = collections.Counter(r for t, _, _ in d for r in t)
            full = (B.DEAL_LENGTH // n) * 3                              # complete rounds: 3 bundles per run
            assert set(cnt) == ids and min(cnt.values()) >= full and max(cnt.values()) <= full + 3
            for r0 in range(B.DEAL_LENGTH // n):                         # complete rounds: once in each slot
                rnd = [t for t, _, _ in d[r0 * n:(r0 + 1) * n]]
                assert all(sorted(t[j] for t in rnd) == sorted(ids) for j in range(3))
            draws = collections.defaultdict(list)
            for t, _, dr in d:
                for r, a in zip(t, dr):
                    draws[r].append(a)
            assert all(v == list(range(len(v))) for v in draws.values())
    B.deal.cache_clear()
    again = B.deal("select", "CL2")
    assert again == B.deal("select", "CL2")
    a = B.fixed_bundles("select", "CL2", 10, 240, CFG)
    b = B.fixed_bundles("select", "CL2", 10, 120, CFG)
    assert [x.key for x in b] == [x.key for x in a[:120]]
    for x, y in zip(a[:120], b):
        assert all(np.array_equal(s.u, t.u) for s, t in zip(x.specs, y.specs))


def test_fixed_bundles_pair_arms_and_seeds_change_only_uniforms():
    a = B.fixed_bundles("select", "CL1", 10, 30, CFG)
    b = B.fixed_bundles("select", "CL1", 10, 30, CFG)                  # a second arm of the same (fold, seed)
    c = B.fixed_bundles("select", "CL1", 11, 30, CFG)
    assert [x.key for x in a] == [x.key for x in b]
    assert all(np.array_equal(s.u, t.u) for x, y in zip(a, b) for s, t in zip(x.specs, y.specs))
    strip = lambda x: {k: v for k, v in x.key.items() if k != "draw_seed"}
    assert [strip(x) for x in a] == [strip(x) for x in c]              # same runs and starts for every cell seed
    assert any(not np.array_equal(s.u, t.u) for x, y in zip(a, c) for s, t in zip(x.specs, y.specs))
    st = B.fixed_bundles("select", "CL1", 10, 30, CFG, "staggered")
    assert all(min(x.offsets) == 0 and max(x.offsets) <= B.STAGGER_MAX for x in st)
    assert [x.key["runs"] for x in st] == [x.key["runs"] for x in a]
    # the same run with the same draw index gets the same uniforms wherever it appears
    seen = {}
    for x in B.fixed_bundles("select", "CL1", 10, 120, CFG):
        for r, dr, s in zip(x.key["runs"], x.key["draws"], x.specs):
            assert s.run_id == r
            if (r, dr) in seen:
                assert np.array_equal(seen[r, dr], s.u)
            seen[r, dr] = s.u


def test_aligned_offsets_come_from_the_frozen_schedules():
    runs = F.all_runs()
    for t, off, _ in B.deal("select", "CL3")[:60]:
        assert tuple(off) in {tuple(int(v) for v in s) for s in B.aligned_schedules([runs[r] for r in t])}
        assert min(off) == 0 and max(off) <= B.MAX_OFFSET


def test_training_bundles_use_three_distinct_training_runs():
    model, _ = smoke_encoders()
    bank = CS.M.HistoryBank(model, cells.data.W, "cpu", h_zero=False)
    train = set(F.parts(0)["train"][F.GROUP])
    tb = B.TrainBundles("CL1", 10, CFG, bank, 0.0)
    assert {r["id"] for r in tb.runs} == train
    seen = collections.Counter()
    for _ in range(300):
        b, tables, borrowed = tb.next()
        assert len(set(b.key["runs"])) == 3 and set(b.key["runs"]) <= train and not any(borrowed)
        assert len(tables) == 3 and tuple(b.offsets) == tuple(b.key["offsets"])
        seen.update(b.key["runs"])
    assert len(seen) > 0.9 * len(train)
    x, y = B.TrainBundles("CL1", 10, CFG, bank, 0.0), B.TrainBundles("CL1", 10, CFG, bank, 0.0)
    assert [x.next()[0].key for _ in range(20)] == [y.next()[0].key for _ in range(20)]


class Guard(dict):
    """The run table with the fold's evaluation runs locked."""
    held = set()

    def __getitem__(self, k):
        assert k not in self.held, f"held-out run {k} was read"
        return super().__getitem__(k)

    def values(self):
        raise AssertionError("all runs were read")

    def items(self):
        raise AssertionError("all runs were read")


def test_training_and_selection_never_read_held_out_runs():
    model, _ = smoke_encoders()
    held = set(F.parts(0)["eval"][F.GROUP])
    for k in range(5):
        F._parts(k)
    F.groups(), F.encoder_fold("CL1"), X.fold("CL1")
    real = F.all_runs()
    Guard.held = held
    orig, F.all_runs = F.all_runs, lambda: Guard(real)
    try:
        B.deal.cache_clear()
        for arm in TT.ARM_NAMES:
            r = TT.train(TT.ARMS[arm], model, CFG, "CL1", 0, "C00", budget=64, hp=dict(TC.hp_of("C00", TINY), n_evals=1),
                         select_bundles=4)
            K.CF.EV.evaluate(r["actor"], TC.score_bundles("CL1", 0, TC.design_of({"score_bundles": 8}), CFG),
                             r["bank"], r["own"], CFG)
    finally:
        F.all_runs = orig
        B.deal.cache_clear()
    for p in sorted(CS.HERE.glob("*.py")):                          # held-out bundles only through cf_core
        if p.name != "test_cltransfer.py":
            s = p.read_text(encoding="utf-8")
            assert 'fixed_bundles("eval"' not in s and "heldout_bundles" not in s, p.name


def _clear_run_caches():
    """Every cache built from the run data (all are rebuilt on the next call)."""
    F.all_runs.cache_clear()
    B.deal.cache_clear()
    X.fold.cache_clear()
    CS.FB._aligned.cache_clear()
    CS.FB._overlap.cache_clear()


class perturbed:
    """Changes every command of the fold's held-out runs in place, at the lowest level (the corpus steps that the
    encoder windows, the run table and the bundles are all built from): each technique moves 17 places in the label
    list, each machine moves to the next machine. Lengths stay, so no run changes from usable to unusable.
    Everything is restored on exit."""

    def __init__(self, fold_id):
        self.held = set(F.parts(F.fold_index(fold_id))["eval"][F.GROUP])

    def __enter__(self):
        labels, mach = CS.CP.LABELS, list(CW.MACHINES)
        self.saved = []
        for s in CS.CP.STEPS:
            if s["run"] in self.held:
                self.saved.append((s, s["techniques_parent"], s["machine"]))
                s["techniques_parent"] = sorted({labels[(CS.CP.LABEL_ID[t] + 17) % len(labels)]
                                                 for t in s["techniques_parent"]})
                s["machine"] = mach[(mach.index(s["machine"]) + 1) % len(mach)]
        assert self.saved
        _clear_run_caches()
        return self

    def __exit__(self, *exc):
        for s, tech, m in self.saved:
            s["techniques_parent"], s["machine"] = tech, m
        _clear_run_caches()
        return False


def _encoder_cells_and_opening(home, root):
    """A fresh encoder, two tiny training cells (central critic + counterfactual credit, and strict IPPO), then a fake
    opening and one held-out evaluation. Returns every number that training and selection produce."""
    shutil.rmtree(home, ignore_errors=True)
    shutil.rmtree(root, ignore_errors=True)
    rec, _ = X.ensure("CL1", 0, "cpu", str(home), max_updates=64)
    d = dict(TINY, enc_home=str(home))
    out = {"encoder": {k: rec[k] for k in ("training_identity", "checkpoint_sha256", "validation", "best_update",
                                           "n_train_windows", "n_validation_windows")}}
    for c in (("MAPPO_CF_silent", "C10", "CL1", 0), ("strict_IPPO", "C00", "CL1", 0)):
        r = K.train_cell(*c, "cpu", root, d)
        out[c] = {k: r[k] for k in ("identity_sha256", "actor_pt_sha256", "curve", "best_update", "selection", "score",
                                    "score_rows_sha256", "cost_per_engaged", "encoder_checkpoint_sha256")}
    paths.write_json(root / K.OPENED, {"opened": "test"})
    out["heldout"] = K.evaluate_cell("MAPPO_CF_silent", "C10", "CL1", 0, "cpu", root, d, n=6)["rows_sha256"]
    return out


def test_held_out_data_cannot_change_encoders_training_or_selection():
    """The decisive leakage check. Every held-out run of CL1 is changed, then the encoder, two training cells and
    their checkpoint selection and score are made again: all must be IDENTICAL to the real-data ones. Positive
    control: the held-out evaluation must change (the perturbation does reach the data that the code reads)."""
    before = paths.fingerprint(F.all_runs())
    orig = {r: (x["commands"], x["positions"]) for r, x in F.all_runs().items()}
    real = _encoder_cells_and_opening(SMOKE / "leak" / "enc", tmp("leak_real"))
    with perturbed("CL1") as p:
        now = F.all_runs()
        assert all(now[r]["commands"] != orig[r][0] and now[r]["positions"] != orig[r][1] for r in p.held)
        assert all((now[r]["commands"], now[r]["positions"]) == orig[r] for r in now if r not in p.held)
        fake = _encoder_cells_and_opening(SMOKE / "leak" / "enc", tmp("leak_perturbed"))
    assert paths.fingerprint(F.all_runs()) == before                    # restored
    assert real["encoder"] == fake["encoder"], "the encoder depends on held-out runs"
    for c in real:
        if c not in ("encoder", "heldout"):
            assert real[c] == fake[c], f"{c}: training or selection depends on held-out runs"
    assert real["heldout"] != fake["heldout"], "positive control: the perturbation did not reach the held-out runs"


def test_leakage_check_detects_a_change_of_one_training_or_select_run():
    """Negative control of the check above: the same perturbation of ONE training run, or of ONE select run, must
    change the encoder and the training cells (the check can see a dependence when there is one)."""
    real = _encoder_cells_and_opening(SMOKE / "leak_neg" / "enc", tmp("leak_neg_real"))
    for split in ("train", "select"):
        p = perturbed("CL1")
        p.held = {sorted(F.parts(0)[split][F.GROUP])[0]}
        with p:
            fake = _encoder_cells_and_opening(SMOKE / "leak_neg" / "enc", tmp("leak_neg_" + split))
        assert real["encoder"] != fake["encoder"], split
        assert all(real[c] != fake[c] for c in real if c not in ("encoder", "heldout")), split


def test_eval_bundles_hold_eval_runs_only():
    """Keys only (no bundle is played): the held-out bundles of every setting hold the fold's evaluation runs."""
    for fid in F.FOLDS:
        ev = set(F.parts(F.fold_index(fid))["eval"][F.GROUP])
        for k in CF.SETTINGS:
            keys = [b.key for b in CF.heldout_bundles(fid, 10, k, CFG)]
            assert len(keys) == CF.BUNDLES[k] and all(set(x["runs"]) <= ev and x["split"] == "eval" for x in keys), k
        assert [b.key["runs"] for b in CF.heldout_bundles(fid, 10, "one_high_slot", CFG)] == \
            [b.key["runs"] for b in CF.heldout_bundles(fid, 10, CF.PRIMARY, CFG)][:240]


# ── no look-ahead inside an episode ─────────────────────────────────────────────────────────────────────────
def _strict_parts(model):
    from eemarl.fusion.reliability import RecentError
    actor, *_ = TT.build(TT.ARMS["MAPPO_CF_silent"], model, 0, "cpu", TT.hp_of("C10"))
    rf = RecentError.from_actor(actor)
    return rf, CS.TSTRICT.OwnHistory(model, cells.data.W, rf, "cpu")


def test_actor_inputs_never_see_future_commands():
    """Within an episode: the commands of one attacker from position m on are changed (or cut off, which also
    changes the run length). Every actor input before that attacker reaches command m must be IDENTICAL; after it,
    the inputs must differ at least once (positive control)."""
    from dataclasses import replace
    model, _ = smoke_encoders()
    bank = CS.M.HistoryBank(model, cells.data.W, "cpu", h_zero=False)
    rf, own = _strict_parts(model)
    src = B.TrainBundles("CL1", 5, CFG, bank, 0.0)
    acts = np.random.default_rng(0).integers(0, CS.MFC.NA, (4096, CS.MFC.A))
    nt = CS.E.NT
    checked = differs = 0
    for _ in range(6):
        bundle, _, _ = src.next()
        k = int(np.argmax([s.horizon for s in bundle.specs]))
        sp = bundle.specs[k]
        m = sp.horizon // 2
        changed = replace(sp, run_id=sp.run_id + " | future changed",
                          commands=sp.commands[:m] + tuple(tuple(sorted({(c + 17) % nt for c in cmd}))
                                                           for cmd in sp.commands[m:]))
        cut = replace(sp, run_id=sp.run_id + " | future cut", commands=sp.commands[:m], u=sp.u[:, :m].copy(),
                      positions=sp.positions[:m].copy(), goal_cmd=sp.goal_cmd[:m].copy())

        def trace(spec_k):
            specs = tuple(spec_k if j == k else s for j, s in enumerate(bundle.specs))
            e = CS.TSTRICT.StrictFrontAdapter(CFG, CS.MFC.WORLD, rf, own=own, strict=True)
            e.reset(B.Bundle(specs, bundle.offsets, bundle.key), [bank.table(s) for s in specs], [False] * len(specs))
            slot = [s.spec.run_id for s in e.env.streams].index(spec_k.run_id)
            out, tick = [], 0
            while not e.done:
                out.append((e.env.streams[slot].t, tuple(np.array(x, copy=True) for x in e.actor_arrays())))
                _, done, _, _ = e.step(acts[tick])
                tick += 1
                if done:
                    break
            return out

        base = trace(sp)
        for var in (trace(changed), trace(cut)):
            for (t0, a0), (t1, a1) in zip(base, var):
                same = t0 == t1 and all(np.array_equal(x, y) for x, y in zip(a0, a1))
                if t0 < m:
                    assert same, f"an actor input before command {m} depends on later commands"
                    checked += 1
                elif not same:
                    differs += 1
    assert checked > 200 and differs > 0, (checked, differs)


def test_own_window_equals_the_encoder_on_seen_commands():
    """The tuning study's check 2 on CasinoLimit: each honeypot's own h is the frozen encoder on exactly the commands
    that honeypot saw (oldest first, at most W of them), and its recent factor is RecentError's on those commands."""
    from types import SimpleNamespace
    model, _ = smoke_encoders()
    W = cells.data.W
    bank = CS.M.HistoryBank(model, W, "cpu")
    rf, own = _strict_parts(model)
    src = B.TrainBundles("CL2", 3, CFG, bank, 0.0)
    rng = np.random.default_rng(3)
    A, NA, NS = CS.MFC.A, CS.MFC.NA, CS.MFC.N_SLOTS
    longest = checked = 0
    for n_b in range(4):
        e = CS.TSTRICT.StrictFrontAdapter(CFG, CS.MFC.WORLD, rf, own=own, strict=True).reset(*src.next())
        slot = {s.spec.run_id: k for k, s in enumerate(e.env.streams)}
        ref = [[[] for _ in range(NS)] for _ in range(A)]
        while not e.done:
            a = rng.integers(0, NA, A) if n_b % 2 else np.roll([3, 5, 4, 2], n_b)
            _, done, info, _ = e.step(a)
            for rec in info["streams"]:
                if rec["ag"] is not None:
                    ref[rec["ag"]][slot[rec["s"]]].append(rec["t"])
            if done:
                break
            assert e._seen == ref
            for i in range(A):
                for k in range(NS):
                    seen = ref[i][k]
                    if not seen:
                        assert not e.s_h[i, k].any()
                        continue
                    sp = e.env.streams[k].spec
                    cmds = tuple(sp.commands[t] for t in seen)
                    fake = SimpleNamespace(run_id=f"own {sp.run_id} {tuple(seen)}", commands=cmds, horizon=len(cmds))
                    table = bank.table(fake)
                    assert np.allclose(e.s_h[i, k], table[len(cmds)], rtol=1e-5, atol=1e-6), (i, k, len(cmds))
                    col = rf.column(table, cmds, len(cmds))
                    assert abs(float(e.s_recent[i, k]) - float(col[len(cmds)])) <= 1e-6
                    longest, checked = max(longest, len(seen)), checked + 1
    assert longest > W and checked > 200, (longest, checked)


def test_bundle_length_and_tick_normaliser():
    runs = F.all_runs()
    ticks = [max(len(runs[r]["commands"]) + o for r, o in zip(t, off)) for t, off, _ in B.deal("select", "CL1")]
    assert max(ticks) <= CS.MAX_STEPS
    import inspect
    assert inspect.signature(CS.AD.Adapter.__init__).parameters["max_steps"].default == 512


# ── cells ───────────────────────────────────────────────────────────────────────────────────────────────────
def test_tiny_cell_resume_and_status():
    smoke_encoders()
    root = tmp("cell")
    c = ("MAPPO_CF_silent", "C10", "CL1", 0)
    try:
        K.train_cell(*c, "cpu", root, TINY, stop_after_update=1)
        raise AssertionError("did not stop")
    except TT.Interrupted:
        pass
    r = K.train_cell(*c, "cpu", root, TINY)
    assert K.train_status(*c, root, TINY, require_actor=True) == "complete"
    assert K.train_status(*c, root, TINY, encoder_here=False) == "complete"
    full = K.train_cell(*c, "cpu", tmp("cell_full"), TINY)
    assert full["curve"] == r["curve"] and full["actor_pt_sha256"] == r["actor_pt_sha256"]
    assert MC.close(full["score"], r["score"]) and r["stage"] == "casinolimit"
    assert r["design"]["casinolimit"]["code"] == K.code_sha() and r["score"]["P1"]["value"] is None
    other = dict(TINY, casinolimit={"version": CS.VERSION, "code": "other"})
    assert TC.cell_status(*c, root, TC.design_of(other)).startswith("invalid")
    assert K.train_status("strict_IPPO", "C00", "CL1", 0, root, TINY) == "missing"
    assert not TC.full_encoder(X.record("CL1", 0, str(ENC)))           # a smoke encoder never counts as production


def test_job_retries_a_transient_windows_lock():
    """A PermissionError while a file is replaced (antivirus) makes the worker run the unit again, which then
    completes with the same cell as an undisturbed run; a lasting lock fails the job."""
    import cltransfer as C
    smoke_encoders()
    real, calls = K.train_cell, []

    def flaky(*a, **kw):
        calls.append(1)
        if len(calls) == 1:
            raise PermissionError("[WinError 5] Access is denied (simulated)")
        return real(*a, **kw)
    job = {"kind": "train", "name": "train retry", "arm": "strict_IPPO", "config": "C00", "fold": "CL1", "seed": 0,
           "device": "cpu", "design": TINY, "root": str(tmp("retry"))}
    K.train_cell, C.RETRIES = flaky, 2
    try:
        kind, msg = C._job(dict(job))
        assert kind == "done" and "after 1 retries" in msg and len(calls) == 2, (kind, msg)
        r0 = paths.read_json(TC.cell_dir("strict_IPPO", "C00", "CL1", 0, job["root"]) / "result.json")
        r1 = real("strict_IPPO", "C00", "CL1", 0, "cpu", tmp("retry_ref"), TINY)
        assert r0["actor_pt_sha256"] == r1["actor_pt_sha256"] and r0["curve"] == r1["curve"]
        K.train_cell = lambda *a, **kw: (_ for _ in ()).throw(PermissionError("lasting lock (simulated)"))
        kind, msg = C._job(dict(job, root=str(tmp("retry_fail"))))
        assert kind == "failed" and "2 attempts" in msg
    finally:
        K.train_cell, C.RETRIES = real, 4


def test_sealed_before_opening():
    root = tmp("sealed")
    for fn in (lambda: K.evaluate_cell("strict_IPPO", "C00", "CL1", 0, root=root, design=TINY),
               lambda: K.reference_cell("CL1", 0, root=root, design=TINY)):
        try:
            fn()
            raise AssertionError("ran before the opening")
        except RuntimeError as ex:
            assert "sealed" in str(ex)


def test_smoke_sandbox_plays_select_runs_and_blocks_production():
    import cltransfer as C
    sel = set(F.parts(0)["select"][F.GROUP])
    assert not C.sandboxed()
    C.sandbox(True)
    try:
        assert C.sandboxed()
        for k in CF.SETTINGS:
            keys = [b.key for b in CF.heldout_bundles("CL1", 10, k, CFG)]
            assert len(keys) == CF.BUNDLES[k] and all(x["split"] == "select" and set(x["runs"]) <= sel for x in keys), k
        for cmd in (C.cmd_encoders, C.cmd_train, C.cmd_summary, C.cmd_verify):
            try:
                cmd(None)
                raise AssertionError(f"{cmd.__name__} ran in the sandbox")
            except SystemExit as ex:
                assert "sandbox" in str(ex)
        assert C._job({"kind": "eval", "name": "x"})[0] == "failed"
    finally:
        C.sandbox(False)
    assert not C.sandboxed() and B.fixed_bundles("eval", "CL1", 10, 4, CFG)[0].key["split"] == "eval"


def test_tiny_open_evaluate_and_decide():
    """End to end in the smoke sandbox (the tiny 'held-out' bundles are select bundles)."""
    import cltransfer as C
    smoke_encoders(seeds=(0, 1))
    root = tmp("e2e")
    folds, seeds, n = ("CL1",), (0, 1), 6
    plan = K.plan(folds, seeds)
    assert len(plan) == 6 and TT.ARMS[plan[0][0]].credit == "cf"
    C.sandbox(True)
    try:
        for c in plan:
            K.train_cell(*c, "cpu", root, TINY)
        paths.write_json(root / K.OPENED, {"opened": "test sandbox"})
        for c in plan:
            K.evaluate_cell(*c, "cpu", root, TINY, n=n)
            assert K.eval_status(*c, root, TINY, n) == "complete", c
        for s in seeds:
            r = K.reference_cell("CL1", s, "cpu", root, TINY, n=n)
            assert K.reference_status("CL1", s, root, n) == "complete" and r["best_fixed"] in CF.CLASSES
        s = K.compute(root, folds, seeds, n, True, TINY, folds)
        assert s["cells"] == 6 and s["references"] == 2 and s["decision"]["conclusion"]
        assert K.markdown(s).startswith("# CasinoLimit transfer") and "P1" not in K.TABLE
        # a marker from other CasinoLimit code is caught
        c = plan[0]
        p = CF.eval_dir(c[0], c[2], c[3], root, c[1]) / K.MARKER
        paths.write_json(p, {"code": "other"})
        assert K.eval_status(*c, root, TINY, n).startswith("invalid")
    finally:
        C.sandbox(False)


# ── the decision rule (hand-made cells) ─────────────────────────────────────────────────────────────────────
def fake(e1, depth, cost_per_engaged):
    n = 100.0
    return {"E1": {"value": e1, "num": e1 * n, "den": n}, "P1": {"value": None, "num": 0.0, "den": 0.0},
            "depth": {"value": depth, "num": depth * n, "den": n},
            "cost_per_bundle": {"value": cost_per_engaged * e1 * n, "num": cost_per_engaged * e1 * n, "den": 1.0}}


BASE = {"E1": 10.0, "depth": 8.0, "cost_per_engaged": 0.70}


def world_of(shift, folds=K.FOLDS, seeds=K.SEEDS, fold_shift=None):
    ev = {}
    for a, c, f, s in K.plan(folds, seeds):
        noise = np.random.default_rng([s, K.FOLDS.index(f), list(TT.ARM_NAMES).index(a)]).normal(0, 0.01, 3)
        v = {m: BASE[m] + shift.get(a, {}).get(m, 0.0) + (fold_shift or {}).get((a, f, m), 0.0)
             + noise[i] * (0.1 if m == "cost_per_engaged" else 1.0) for i, m in enumerate(BASE)}
        ev[a, c, f, s] = {CF.PRIMARY: fake(v["E1"], v["depth"], v["cost_per_engaged"])}
    return ev


def endpoint(d, m):
    return next(e for e in d["endpoints"] if e["metric"] == m)


def test_decision_rule():
    assert [e["metric"] for e in K.CRITERIA["primary"]["endpoints"]] == ["E1", "depth", "cost_per_engaged"]
    assert K.DECISIVE == K.FOLDS and K.CRITERIA["primary"]["min_folds_right_sign"] == 4
    sh = {"MAPPO_CF_silent": {"E1": 1.0, "cost_per_engaged": -0.07}, "IPPO_CF_strict": {"E1": 1.0, "cost_per_engaged": -0.07}}
    d = K.decide(world_of(sh))
    assert endpoint(d, "E1")["pass"] and endpoint(d, "cost_per_engaged")["pass"] and not endpoint(d, "depth")["pass"]
    att = {a["about"]: a["decision"] for a in endpoint(d, "E1")["attribution"]}
    assert att == {"central critic": "FAIL", "counterfactual credit": "PASS"}
    assert endpoint(d, "depth")["attribution"][0]["decision"].startswith("not decided")
    assert "not about MAPPO over IPPO" in d["conclusion"] and "CasinoLimit" in d["conclusion"]
    assert endpoint(d, "E1")["guard_metric"] is None and endpoint(d, "E1")["checks"]["guard_holds"]
    assert abs(endpoint(d, "cost_per_engaged")["minimum"] - 0.05 * endpoint(d, "cost_per_engaged")["strict_IPPO_level"]) < 1e-12
    d = K.decide(world_of({"MAPPO_CF_silent": {"depth": 1.0}}))
    assert endpoint(d, "depth")["pass"] and "the central critic is needed" in d["conclusion"]
    d = K.decide(world_of({"MAPPO_CF_silent": {"E1": 0.3}}))
    e = endpoint(d, "E1")
    assert not e["pass"] and e["checks"]["holm_p_below_0.05_right_sign"] and not e["checks"]["difference_reaches_minimum"]
    assert d["conclusion"] == K.CRITERIA["conclusions"]["nothing_passes"]
    # cost: cheaper but E1 lost by more than 5% -> fails on the guard only
    d = K.decide(world_of({"MAPPO_CF_silent": {"cost_per_engaged": -0.07, "E1": -0.8}}))
    e = endpoint(d, "cost_per_engaged")
    assert not e["pass"] and [k for k, v in e["checks"].items() if not v] == ["guard_holds"]
    d = K.decide(world_of({"MAPPO_CF_silent": {"cost_per_engaged": +0.07}}))
    assert not endpoint(d, "cost_per_engaged")["pass"]
    # one fold with the wrong sign is allowed (4 of 5), two are not
    fs = {("MAPPO_CF_silent", "CL3", "E1"): -5.0}
    d = K.decide(world_of({"MAPPO_CF_silent": {"E1": 2.0}}, fold_shift=fs))
    assert endpoint(d, "E1")["folds_right_sign"] == 4 and endpoint(d, "E1")["checks"]["enough_folds_right_sign"]
    fs[("MAPPO_CF_silent", "CL5", "E1")] = -5.0
    d = K.decide(world_of({"MAPPO_CF_silent": {"E1": 4.0}}, fold_shift=fs))
    assert not endpoint(d, "E1")["checks"]["enough_folds_right_sign"] and not endpoint(d, "E1")["pass"]
    for e in d["endpoints"]:
        assert e["p_holm"] >= e["p_two_sided"] - 1e-15


def test_criteria_and_tuned_configs():
    assert K.TUNED == {"strict_IPPO": "C00", "MAPPO_CF_silent": "C10", "IPPO_CF_strict": "C10"}
    assert len(K.plan()) == K.CRITERIA["cells"] == 150 and len(K.pairs()) == K.CRITERIA["encoders"] == 50
    assert K.CRITERIA["evaluation"] == CF.BUNDLES
    if K.TUNED_JSON.exists():
        assert K.tuned_from_file() == K.TUNED


if __name__ == "__main__":
    names = sys.argv[1:] or [n for n in dir() if n.startswith("test_")]
    for n in names:
        globals()[n]()
        print("PASS", n)
