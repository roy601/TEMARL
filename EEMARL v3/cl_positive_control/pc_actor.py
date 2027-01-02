# -*- coding: utf-8 -*-
"""EEMARL v3 on CasinoLimit: the positive control (exploratory, development data; PROTOCOL.md).

Question. On CasinoLimit EEMARL v3 equals comparator (a) (the opened confirmation, 2026-12-30). The best rule that knows
the command each attack is about to run (`joint:current_goal_burn`) beats (a) on all four endpoints, and no deployable
rule does. Does the same learner find that gain when its actor is GIVEN the same information? If yes, CasinoLimit's
limit is the information a deployable defender has; if no, the learning rule itself (reward, selection) also limits.

Two arms, same process code, same BC start, same seeds, same budget, same selection, same device per computer:
  mappo_cf        EEMARL v3 exactly as confirmed (v3_stage4.train_cell with arm mappo_cf; every frozen function).
  mappo_cf_pact   the same, with a privileged ACTOR: each honeypot's input also has, per attack slot, four parts of
                  v3_stage4.privileged_block (0.5's privileged critic block): 'now' (the attack runs a command at this
                  tick), 'cmd' (that command's techniques), 'zone' (the zone it runs in) and 'goal' (it is a goal
                  command) = the information of `joint:current_goal_burn` (the exposure part is the burn posterior
                  the actor already reads). The block goes into the actor's extra branch only (first layer widened;
                  its last layer starts at zero), so the start policy is the BC start bit for bit: train_cell's own
                  check (the start's score must equal its Stage 3b result) tests this in every cell. The central
                  critic sees the same features (it reads the actor's features after the global state).

Nothing on disk is changed. In a worker process, configure() loads CasinoLimit with comparator (a) as the teacher
(v3_confirm.configure), applies the GPU update when V3_DEVICE=cuda (v3_gpu.apply), and installs five switches that do
nothing unless a pact cell is running: ConcurrentEnv.view (a dict subclass carrying its environment; same keys and
values), v3_stage3b.make_features (+ the privileged columns), v3_stage4.S3 (the module with DIM widened),
v3_stage4.load_start (the frozen loader, then the widened actor). A control cell runs with every switch off, so it is
the frozen code path.

Data: CL1 and CL4 (the development folds) x seeds 10-19, training and select runs only (v3_confirm's guard refuses
evaluation bundles). Comparator (a) and the privileged rule are read from the development jobs on the same bundles
(results/standing_zones_cl, results/headroom/casinolimit_privesc; bundle keys checked).

  python pc_actor.py --smoke                                  (tiny starts and cells, temporary folder)
  python pc_actor.py --starts --cells --tag pc1 --seeds 10-14 --workers-starts 10 --workers-cells 12
  python pc_actor.py --report --tags pc1,pc2                   (after both computers committed their cells)
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import json
import math
import os
import platform
import shutil
import sys
import tempfile
import time
import types
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

HERE = Path(__file__).resolve().parent                  # EEMARL v3/cl_positive_control
V3DIR = HERE.parent
if str(V3DIR) not in sys.path:
    sys.path.insert(0, str(V3DIR))
import v3_setup as V  # noqa: E402  first

import numpy as np  # noqa: E402

VERSION = "EEMARL v3 CasinoLimit positive control 0.1 (2027-01-02)"
DATASET = "casinolimit"
FOLDS = ("CL1", "CL4")                                  # v3_setup.DEV_FOLDS["casinolimit"]
SEEDS = tuple(range(10, 20))                            # the development seeds of Stages 2-4 and the addendum
CONTROL, PACT = "mappo_cf", "mappo_cf_pact"
ARMS = (CONTROL, PACT)
PARTS = ("now", "cmd", "zone", "goal")                  # of v3_stage4._priv_layout, per attack slot
INIT_SEED = 7_000_000                                   # + cell seed: the new first-layer columns
PRIV_RULE = "joint:current_goal_burn"                   # the best privileged rule on CasinoLimit (Stage 1)
RESULTS = HERE / "results"
GAMMA = 0.75                                            # as CRITERIA_v3 revision 1
START_GB, CELL_GB = 3.5, 1.5                            # host memory per worker (Run-Confirm.ps1's figures)
_FILE_SHA = hashlib.sha256(Path(__file__).read_bytes().replace(b"\r\n", b"\n")).hexdigest()
STATE = {"on": False, "installed": False, "idx": None, "width": None, "max_steps": None, "frozen": {}, "proxy": None,
         "features_class": None}


# ── the world of this process and the switches ────────────────────────────────────────────────────────────────────
def configure():
    """CasinoLimit with comparator (a) as the teacher (v3_confirm.configure, no opening), the GPU update if
    V3_DEVICE=cuda, and the pact switches (off)."""
    import v3_confirm as C
    import v3_gpu as G
    w = C.configure(DATASET, False)
    G.apply()
    install()
    return w


def _init_worker():
    configure()


class _View(dict):
    """env.view()'s dict with the environment that made it (an attribute, not a key: every key and value is the frozen
    view's). Copies are plain dicts."""
    __slots__ = ("env",)

    def __copy__(self):
        return dict(self)

    def __deepcopy__(self, memo):
        return copy.deepcopy(dict(self), memo)

    def __reduce_ex__(self, protocol):
        return (dict, (dict(self),))


def priv_index():
    """Columns of v3_stage4.privileged_block that the pact actor reads (PARTS of every attack slot, in slot order)."""
    import v3_stage4 as S4
    w = V.world()
    parts, D = S4._priv_layout()
    idx = [k * D + j for k in range(w.AD.N_SLOTS) for p in PARTS for j in range(*parts[p])]
    return np.asarray(idx, np.int64)


def priv_rows(env):
    """(width,) float32: the pact columns of the environment at this tick (before the honeypots answer)."""
    import v3_stage4 as S4
    ad = types.SimpleNamespace(env=env, max_steps=STATE["max_steps"])
    return S4.privileged_block(ad)[STATE["idx"]]


class _Proxy:
    """v3_stage3 with DIM = the actor's width (Stage 4 sizes its rollout and critic arrays with S3().DIM)."""

    def __init__(self, mod, dim):
        object.__setattr__(self, "_m", mod)
        object.__setattr__(self, "DIM", int(dim))

    def __getattr__(self, k):
        return getattr(object.__getattribute__(self, "_m"), k)


def widen(actor, seed):
    """The BC actor with the extra branch's first layer widened by the pact columns. Its input order is
    [x[:, :S0], x[:, M0:] (memory, then the pact columns), slot sum, slot max], so the new columns go after the memory
    columns. Old weights are copied; new columns are drawn U(-1/sqrt(old fan-in), +) from a generator seeded with
    INIT_SEED + seed. The extra branch's last layer is zero in a BC start, so the logits are unchanged."""
    import v3_stage3 as S3M
    import v3_stage4 as S4
    torch = S4._torch()
    a = copy.deepcopy(actor)
    old = a.extra[0]
    cut, P = S3M.S0 + S3M.M_DIM, STATE["width"]
    new = torch.nn.Linear(old.in_features + P, old.out_features)
    g = torch.Generator().manual_seed(INIT_SEED + int(seed))
    bound = 1.0 / math.sqrt(old.in_features)
    with torch.no_grad():
        cols = torch.empty(old.out_features, P).uniform_(-bound, bound, generator=g)
        new.weight.copy_(torch.cat([old.weight[:, :cut], cols, old.weight[:, cut:]], 1))
        new.bias.copy_(old.bias)
    a.extra[0] = new
    return a


def install():
    """The pact switches of this process (idempotent). Each does the frozen thing while STATE['on'] is False."""
    if STATE["installed"]:
        return
    import v3_stage3 as S3M
    import v3_stage3b as S3B
    import v3_stage4 as S4
    w = V.world()
    STATE["idx"] = priv_index()
    STATE["width"] = int(STATE["idx"].size)
    STATE["max_steps"] = float(w.MA.FrontAdapter(w.cfg, w.crules).max_steps)
    STATE["proxy"] = _Proxy(S3M, S3M.DIM + STATE["width"])
    fz = STATE["frozen"]
    fz.update(view=w.S.ConcurrentEnv.view, make_features=S3B.make_features, S3=S4.S3, load_start=S4.load_start,
              base_dim=S3M.DIM)

    class PactFeatures(S3B.Features):
        """v3_stage3b's features + the pact columns (the same for the four honeypots: every attack's current
        command; each honeypot's own zone is already in its features)."""

        def build(self, view):
            X, label, act = super().build(view)
            env = getattr(view, "env", None)
            if env is None:
                raise RuntimeError("a view without its environment: the pact switch was off when it was made")
            p = priv_rows(env)
            return np.concatenate([X, np.repeat(p[None].astype(X.dtype), X.shape[0], 0)], 1), label, act

    STATE["features_class"] = PactFeatures

    def view(self):
        v = fz["view"](self)
        if not STATE["on"]:
            return v
        out = _View(v)
        out.env = self
        return out

    def make_features(env, cfg, fold):
        if not STATE["on"]:
            return fz["make_features"](env, cfg, fold)
        return PactFeatures(env, cfg, fold, S3B.A_BASE, S3B.A_ZONES, S3B.SCOPE)   # as the frozen make_features

    def s3():
        return STATE["proxy"] if STATE["on"] else fz["S3"]()

    def load_start(fold, seed, root=S4.START_ROOT):
        actor, res, d = fz["load_start"](fold, seed, root)
        return (widen(actor, seed) if STATE["on"] else actor), res, d

    w.S.ConcurrentEnv.view = view
    S3B.make_features = make_features
    S4.S3 = s3
    S4.load_start = load_start
    STATE["installed"] = True


class pact_on:
    """with pact_on(): ... runs with the pact switches on."""

    def __enter__(self):
        install()
        STATE["on"] = True
        return self

    def __exit__(self, *exc):
        STATE["on"] = False
        return False


def code_identity():
    import v3_gpu as G
    import v3_stage4 as S4
    return V.world().paths.fingerprint({"version": VERSION, "file": _FILE_SHA, "stage4": S4.code_identity(),
                                        "parts": list(PARTS), "init_seed": INIT_SEED, "gpu": G.identity()})


# ── starts ────────────────────────────────────────────────────────────────────────────────────────────────────────
def run_starts(root, workers, seeds, smoke=False):
    """BC starts of comparator (a) (v3_confirm.run_starts: Stage 3b's run_cell), their gate, and the teacher check
    (the start's teacher summary = the zone-standing addendum's (a) exactly; not in the smoke). -> problems."""
    import v3_confirm as C
    folds = FOLDS[:1] if smoke else FOLDS
    g = C.run_starts(DATASET, root, workers, smoke=smoke, folds=folds, seeds=seeds)
    problems = [] if smoke or g["gate"]["passed"] else ["the start gate failed (starts/STAGE3B.md)"]
    if not smoke:                                    # (a smoke start is tiny: its gate is not a check)
        bad = C.dev_teacher_check(DATASET, root, folds, seeds)
        if bad:
            problems.append(f"teacher summary differs from the zone-standing addendum in {bad}")
    return problems


# ── cells ─────────────────────────────────────────────────────────────────────────────────────────────────────────
def cell_dir(root, arm, fold, seed):
    return Path(root) / "cells" / arm / fold / f"s{seed}"


def _cell_job(job):
    import v3_confirm as C
    import v3_gpu as G
    import v3_stage4 as S4
    arm, fold, seed, out, smoke, sroot = job
    out = Path(out)
    if arm == PACT:
        with pact_on():
            r = S4.train_cell(CONTROL, C.SCALE, fold, seed, out, smoke, Path(sroot))
    else:
        r = S4.train_cell(CONTROL, C.SCALE, fold, seed, out, smoke, Path(sroot))
    dev = G.record()
    if not G.active():                               # no GPU switch in this process: the frozen CPU update ran
        dev["device"] = "cpu"
    (out / "DEVICE.json").write_text(json.dumps(dev, indent=1), encoding="utf-8")
    cell = {"version": VERSION, "arm": arm, "trained_as": CONTROL, "fold": fold, "seed": int(seed),
            "privileged_actor": arm == PACT, "parts": list(PARTS) if arm == PACT else [],
            "actor_extra_columns": STATE["width"] if arm == PACT else 0,
            "critic_width": r["values"]["critic_width"], "code": code_identity(), "device": dev,
            "computer": platform.node(), "problems": r["problems"], "smoke": bool(smoke),
            "written": time.strftime("%Y-%m-%dT%H:%M:%S")}
    (out / "CELL.json").write_text(json.dumps(cell, indent=1), encoding="utf-8")
    return arm, fold, seed, r["seconds"], r["chosen_update"], S4.val(r["score"]["chosen"], "E1"), \
        S4.val(r["score"]["start"], "E1"), r["problems"], dev.get("device")


def cell_jobs(root, seeds, smoke=False):
    import v3_confirm as C
    now, jobs = code_identity(), []
    folds = FOLDS[:1] if smoke else FOLDS
    for s in seeds:                                  # seed first: a run that stops early keeps whole pairs
        for f in folds:
            for arm in ARMS:
                d = cell_dir(root, arm, f, s)
                if not smoke and (d / "CELL.json").exists() and (d / "result.json").exists() and (d / "actor.pt").exists():
                    old = json.loads((d / "CELL.json").read_text("utf-8"))
                    if old.get("code") == now and not old.get("problems"):
                        continue
                jobs.append((arm, f, int(s), str(d), smoke, str(C.start_root(root))))
    return jobs


def run_cells(root, workers, seeds, smoke=False):
    import v3_gpu as G
    jobs = cell_jobs(root, seeds, smoke)
    n_all = len(ARMS) * len(FOLDS[:1] if smoke else FOLDS) * len(seeds)
    print(f"cells: {len(jobs)} to run ({n_all - len(jobs)} already done)", flush=True)
    problems, t0 = [], time.time()

    def show(k, n, r):
        flag = f" PROBLEM {'; '.join(r[7])}" if r[7] else ""
        print(f"[{k}/{n}] {r[0]} {r[1]} s{r[2]} ({r[8]}): {r[3]:.0f}s, chosen update {r[4]}, E1 (select runs) "
              f"{r[5]:.3f} (start {r[6]:.3f}){flag} ({time.time() - t0:.0f}s)", flush=True)
        if r[7]:
            problems.append(f"{r[0]} {r[1]} s{r[2]}: {'; '.join(r[7])}")

    if workers <= 1:
        for k, j in enumerate(jobs, 1):
            show(k, len(jobs), _cell_job(j))
        return problems
    G.clear_slots()
    with ProcessPoolExecutor(max_workers=workers, initializer=_init_worker) as ex:
        futs = [ex.submit(_cell_job, j) for j in jobs]
        for k, fu in enumerate(as_completed(futs), 1):
            show(k, len(jobs), fu.result())
    return problems


# ── report ────────────────────────────────────────────────────────────────────────────────────────────────────────
def _val(s, m):
    v = s.get(m) if s else None
    return v.get("value") if isinstance(v, dict) else v


def collect_results(tags):
    """{'a' | 'priv' | 'start' | arm: {fold: {seed: summary}}} over the tags' cells, and per-cell records."""
    import v3_stage3b as S3B
    per = {k: {} for k in ("a", "priv", "start", *ARMS)}
    cells, problems = [], []
    for tag in tags:
        root = RESULTS / tag
        for arm in ARMS:
            for f in FOLDS:
                for p in sorted((root / "cells" / arm / f).glob("s*/result.json")):
                    r = json.loads(p.read_text("utf-8"))
                    c = json.loads((p.parent / "CELL.json").read_text("utf-8"))
                    s = int(r["seed"])
                    if c.get("arm") != arm or c.get("fold") != f or int(c.get("seed")) != s or r["fold"] != f:
                        problems.append(f"{p}: arm, fold or seed differs from its folder")
                    if s in per[arm].get(f, {}):
                        problems.append(f"{arm} {f} s{s} appears twice (tags)")
                    per[arm].setdefault(f, {})[s] = r["score"]["chosen"]
                    st = per["start"].setdefault(f, {})
                    if s in st and json.loads(json.dumps(st[s])) != json.loads(json.dumps(r["score"]["start"])):
                        problems.append(f"{f} s{s}: the two arms' starts score differently (not the same start)")
                    st.setdefault(s, r["score"]["start"])
                    problems += [f"{arm} {f} s{s}: {x}" for x in r.get("problems", [])]
                    cells.append({"tag": tag, "arm": arm, "fold": f, "seed": s, "device": c["device"].get("device"),
                                  "computer": c.get("computer"), "chosen_update": r["chosen_update"],
                                  "chosen_is_start": r["chosen_is_start"], "seconds": r["seconds"],
                                  "score_keys_sha256": r["bundles"]["score_keys_sha256"],
                                  "final_lambda": r["final_lambda"]})
    for f in FOLDS:
        for s in sorted(set(per[CONTROL].get(f, {})) | set(per[PACT].get(f, {}))):
            ja = json.loads((V.RESULTS / "standing_zones_cl" / "jobs" / f"{f}_s{s}.json").read_text("utf-8"))
            jh = json.loads((V.RESULTS / "headroom" / "casinolimit_privesc" / "jobs" / f"{f}_s{s}.json").read_text("utf-8"))
            keys = {c["score_keys_sha256"] for c in cells if c["fold"] == f and c["seed"] == s}
            if keys != {ja["bundle_keys_sha256"]} or ja["bundle_keys_sha256"] != jh["bundle_keys_sha256"]:
                problems.append(f"{f} s{s}: the cells' score bundles are not the development jobs' bundles")
            per["a"].setdefault(f, {})[s] = ja["rules"][S3B.A_NAME]["summary"]
            per["priv"].setdefault(f, {})[s] = jh["rules"][PRIV_RULE]["summary"]
    return per, cells, problems


def report(tags, out_dir=RESULTS):
    import v3_confirm as C
    import v3_headroom as HR
    per, cells, problems = collect_results(tags)
    pairs = sorted((f, s) for f in FOLDS for s in set(per[CONTROL].get(f, {})) & set(per[PACT].get(f, {})))
    lv = {k: {m: HR.level({f: per[k][f] for f in FOLDS if f in per[k]}, m) for m in C.METRICS} for k in per}
    decision = C.decide({"a": per["a"], "x": per[PACT]}, "x", FOLDS, DATASET) if pairs else {}
    control = C.decide({"a": per["a"], "x": per[CONTROL]}, "x", FOLDS, DATASET) if pairs else {}
    contrasts = {}
    for name, x, y in (("pact - (a)", PACT, "a"), ("control - (a)", CONTROL, "a"), ("pact - control", PACT, CONTROL),
                       ("start - (a)", "start", "a"), ("privileged rule - (a)", "priv", "a"),
                       ("pact - privileged rule", PACT, "priv")):
        contrasts[name] = {m: {"contrast": HR.contrast(per[x], per[y], m),
                               "prob_better": C.prob_better(per[x], per[y], m, FOLDS)} for m in C.METRICS}
    gap = {}
    for m in C.METRICS:
        full = None if lv["priv"][m] is None or lv["a"][m] is None else lv["priv"][m] - lv["a"][m]
        got = None if lv[PACT][m] is None or lv["a"][m] is None else lv[PACT][m] - lv["a"][m]
        gap[m] = None if not full else got / full
    passed = bool(decision) and all(decision[m]["passed"] for m in C.METRICS)
    out = {"version": VERSION, "written": time.strftime("%Y-%m-%dT%H:%M:%S"), "tags": list(tags), "folds": list(FOLDS),
           "pairs": len(pairs), "levels": lv, "decision_pact_vs_a": decision, "control_vs_a": control,
           "contrasts": contrasts, "share_of_privileged_gap": gap, "passed": passed, "cells": cells,
           "problems": problems,
           "label": "development data (select runs of CL1/CL4), after the CasinoLimit opening: exploratory; it does not "
                    "change the confirmation"}
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "REPORT.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    write_md(out, out_dir / "REPORT.md")
    print("wrote", out_dir / "REPORT.md")
    return out


def _f(x, d=3):
    return "-" if x is None else f"{x:.{d}f}"


def write_md(o, path):
    import v3_confirm as C
    M = C.METRICS
    L = ["# EEMARL v3 on CasinoLimit: positive control (privileged actor)", "",
         f"{VERSION}. {o['label']}. Tags: {', '.join(o['tags'])}; {o['pairs']} paired (fold, seed) runs, folds "
         f"{', '.join(o['folds'])}.", "",
         "The pact arm is EEMARL v3 whose actor also sees each attack's current command (techniques, zone, goal flag): "
         f"the information of `{PRIV_RULE}`. Decision rule (PROTOCOL.md, set before the runs): the pact arm passes if "
         "it beats comparator (a) on all four endpoints under CRITERIA_v3's rule (P(better) >= 0.75, Holm, both folds, "
         "guards).", "", "## Levels (mean of fold means)", "",
         "| | " + " | ".join(M) + " |", "|---|" + "---|" * len(M)]
    names = {"a": "comparator (a)", "start": "BC start", CONTROL: "EEMARL v3 (control)", PACT: "EEMARL v3 + current command",
             "priv": f"rule {PRIV_RULE}"}
    for k in ("a", "start", CONTROL, PACT, "priv"):
        L.append(f"| {names[k]} | " + " | ".join(_f(o["levels"][k][m]) for m in M) + " |")
    L += ["", "## Pact arm vs comparator (a) (the decision)", "", "| endpoint | gain | P(better) | Holm p | both folds | guard | passed |",
          "|---|---|---|---|---|---|---|"]
    for m in M:
        d = o["decision_pact_vs_a"].get(m, {})
        if not d or "checks" not in d:
            L.append(f"| {m} | - | - | - | - | - | no |")
            continue
        pb = d["prob_better"] or {}
        L.append(f"| {m} | {_f(d['gain'])} | {_f(pb.get('p'), 2)} | {_f(d['holm_p'], 4)} | "
                 f"{'yes' if d['checks']['all_folds'] else 'no'} | {'yes' if d['checks']['guard'] else 'no'} | "
                 f"{'yes' if d['passed'] else 'no'} |")
    L += ["", f"**Result: {'PASS' if o['passed'] else 'FAIL'}** "
              + ("(the learner finds the headroom when it has the information: CasinoLimit's limit is the information "
                 "a deployable defender has)." if o["passed"] else
                 "(with the information, the learner still does not beat (a) on all four: the learning rule, reward or "
                 "selection also limit CasinoLimit)."), "",
          "## Other contrasts (better-signed gain, P(better))", "",
          "| contrast | " + " | ".join(M) + " |", "|---|" + "---|" * len(M)]
    for name, c in o["contrasts"].items():
        cells = []
        for m in M:
            cm, pb = c[m]["contrast"], c[m]["prob_better"]
            cells.append("-" if cm is None else f"{_f(C.BETTER[m] * cm['mean'])} ({_f(pb['p'] if pb else None, 2)})")
        L.append(f"| {name} | " + " | ".join(cells) + " |")
    L += ["", "Share of the privileged rule's gain over (a) that the pact arm reaches: "
          + ", ".join(f"{m} {_f(o['share_of_privileged_gap'][m], 2)}" for m in M) + ".", "",
          "## Cells", "", "| tag | arm | fold | seed | device | chosen update | minutes |", "|---|---|---|---|---|---|---|"]
    for c in sorted(o["cells"], key=lambda c: (c["tag"], c["arm"], c["fold"], c["seed"])):
        L.append(f"| {c['tag']} | {c['arm']} | {c['fold']} | {c['seed']} | {c['device']} | {c['chosen_update']} | "
                 f"{c['seconds'] / 60:.1f} |")
    L += ["", "Problems: " + ("none" if not o["problems"] else "; ".join(o["problems"])), ""]
    path.write_text("\n".join(L), encoding="utf-8")


# ── smoke and command line ────────────────────────────────────────────────────────────────────────────────────────
def smoke(check=None):
    """Tiny starts and both arms on CL1 s10 in a temporary folder (one process); `check(folder)` (tests) may look at
    the cells before the folder is removed. -> problems."""
    tmp = Path(tempfile.mkdtemp(prefix="pc_smoke_"))
    try:
        configure()
        probs = run_starts(tmp, 1, (10,), smoke=True)
        probs += run_cells(tmp, 1, (10,), smoke=True)
        for arm in ARMS:
            c = json.loads((cell_dir(tmp, arm, "CL1", 10) / "CELL.json").read_text("utf-8"))
            if c["privileged_actor"] != (arm == PACT):
                probs.append(f"{arm}: wrong actor")
        if check is not None:
            probs += check(tmp)
        return probs
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def parse_seeds(text):
    out = []
    for part in str(text).split(","):
        part = part.strip()
        if "-" in part:
            a, b = part.split("-")
            out += list(range(int(a), int(b) + 1))
        elif part:
            out.append(int(part))
    bad = [s for s in out if s not in SEEDS]
    if bad or not out or len(set(out)) != len(out):
        raise ValueError(f"seeds must be distinct development seeds {SEEDS[0]}-{SEEDS[-1]} (got {text})")
    return tuple(out)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--tag", default="")
    ap.add_argument("--seeds", default="10-19")
    ap.add_argument("--starts", action="store_true")
    ap.add_argument("--cells", action="store_true")
    ap.add_argument("--report", action="store_true")
    ap.add_argument("--tags", default="", help="--report: the computers' tags, comma separated")
    ap.add_argument("--smoke", action="store_true")
    ap.add_argument("--workers-starts", type=int, default=1)
    ap.add_argument("--workers-cells", type=int, default=1)
    ap.add_argument("--device", choices=("cpu", "cuda"), default="cpu")
    ap.add_argument("--gpu-slots", type=int, default=0)
    a = ap.parse_args(argv)
    import v3_gpu as G
    if a.device == "cuda":
        if a.gpu_slots < 1:
            ap.error("--device cuda needs --gpu-slots >= 1 (v3_gpu.py --probe gives the number)")
        os.environ[G.ENV_DEVICE] = "cuda"
        os.environ[G.ENV_SLOTS] = str(a.gpu_slots)
        os.environ.setdefault(*G.CUBLAS)
    if a.smoke:
        p = smoke()
        print("SMOKE", "PASS" if not p else "FAIL: " + "; ".join(p))
        return 0 if not p else 1
    if a.report:
        configure()
        tags = [t for t in a.tags.split(",") if t] or ([a.tag] if a.tag else [])
        if not tags:
            ap.error("--report needs --tags")
        o = report(tags)
        return 0 if not o["problems"] else 4
    if not a.tag or not all(c.isalnum() or c in "-_" for c in a.tag):
        ap.error("--tag: letters, digits, - and _ only")
    seeds = parse_seeds(a.seeds)
    root = RESULTS / a.tag
    configure()
    if a.starts:
        p = run_starts(root, max(1, a.workers_starts), seeds)
        if p:
            print("STARTS FAIL:", "; ".join(p))
            return 2
        print(f"starts: gate PASS and teacher = comparator (a) exactly ({root / 'starts' / 'STAGE3B.md'})")
    if a.cells:
        p = run_cells(root, max(1, a.workers_cells), seeds)
        if p:
            print("CELLS WITH PROBLEMS:", "; ".join(p))
            return 4
        print(f"cells done: {root / 'cells'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
