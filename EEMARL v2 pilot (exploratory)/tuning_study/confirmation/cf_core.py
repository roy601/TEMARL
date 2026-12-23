# -*- coding: utf-8 -*-
"""Confirmation stage of the tuning study (PROTOCOL.md 1.0 sections 7 and 8; CRITERIA.json `confirmation`, `primary`,
`attribution`, `conclusions`). Lives in its own folder so that no stage-A/B file (tuning_study/*.py) can read a held-out run.
Built 2026-12-23 after stages A and B, on the study owner's instruction.

Training cells are the tuning study's own `ts_cell.run_cell` (identical code, design and identity), only in another
folder and on folds MF1-MF5 x seeds 10-19. New here, and nothing else:

  evaluate_cell     the selected actor of one cell on the fold's HELD-OUT (eval) runs: 480 bundles in `primary`, 240 in
                    each of `one_high_slot`, `no_dead_end_risk`, `staggered_starts` (multifront's settings, bundles and
                    seeds; `muted` skipped). Before that it re-scores the saved actor on the cell's 240 fresh select
                    bundles and must reproduce the stored score exactly (the reload path is the trained one).
  reference_cell    per (fold, seed), no training: each of the six response classes for every honeypot, and uniformly
                    random responses, on the same held-out bundles. Best fixed response = the class with the highest
                    (E1, P1) on the cell's 240 fresh select bundles (lower class index on a tie).
  analyse           the frozen decision rule: family F1 over four endpoints (Holm), family F2 only for endpoints that
                    passed, the frozen conclusion sentences; descriptive tables beside it.

Both evaluation functions refuse to run before <root>/HELDOUT_OPENED.json exists (confirm.py open).
"""
from __future__ import annotations

import sys
from pathlib import Path

CHERE = Path(__file__).resolve().parent                          # tuning_study/confirmation
if str(CHERE.parent) not in sys.path:
    sys.path.insert(0, str(CHERE.parent))

from ts_common import CRITERIA, DEFAULT, VERSION, A, NA, S, M, E, cells, code_identity, paths  # noqa: E402,F401

import time  # noqa: E402

import numpy as np  # noqa: E402
import torch  # noqa: E402

import analysis as MAN  # noqa: E402  multifront's paired() and holm(), read-only
import mf_bundles as B  # noqa: E402
import mf_cell as MC  # noqa: E402  settings, pack/unpack, write_gz/read_gz, check_rows, close
import mf_encoders as X  # noqa: E402
import ts_cell as CL  # noqa: E402
import ts_evaluate as EV  # noqa: E402
import ts_train as TT  # noqa: E402
from mf_actor import AnnounceActor  # noqa: E402
from mf_adapter import FrontAdapter  # noqa: E402
from ts_strict import OwnHistory  # noqa: E402

CONF = CRITERIA["confirmation"]
FOLDS = tuple(CONF["folds"])                                     # MF1 .. MF5
SEEDS = tuple(range(10, 20))                                     # "10-19"
DECISIVE = tuple(CRITERIA["primary"]["decisive_folds"])          # MF1, MF3, MF4
PRIMARY = MC.PRIMARY
SETTINGS = {k: v for k, v in MC.SETTINGS.items() if k != "muted"}   # muted equals primary for silent arms
BUNDLES = {PRIMARY: CONF["evaluation"]["primary"], "one_high_slot": CONF["evaluation"]["one_high_slot"],
           "no_dead_end_risk": CONF["evaluation"]["no_dead_end_risk"],
           "staggered_starts": CONF["evaluation"]["staggered_starts"]}
CLASSES = tuple(E.ACTIONS)                                       # index 0 = null_response = "ordinary"
REFERENCES = tuple(f"fixed_{c}" for c in CLASSES) + ("random",)
RANDOM_SEED = 74_000_000                                         # + (cell seed, bundle index): random reference draws
ROOT = CL.RESULTS / "confirmation"
OPENED = "HELDOUT_OPENED.json"
LABEL = "second look at opened runs"
if set(BUNDLES) != set(SETTINGS) or (B.FINAL_BUNDLES, B.SENSITIVITY_BUNDLES) != (480, 240) or len(CLASSES) != NA \
        or CLASSES[0] != "null_response" or len(SEEDS) != 10 or CONF["cells"][0]["seeds"] != "10-19":
    raise RuntimeError("confirmation settings do not match PROTOCOL.md section 7")


def code_sha():
    """This file's bytes plus the tuning study's own code identity."""
    return paths.fingerprint({"confirm": paths.sha_lf(CHERE / "cf_core.py"), "tuning": code_identity()})


# ── plan ────────────────────────────────────────────────────────────────────────────────────────────────────
def configs_of(tuned):
    """{arm: (tuned, C00)}; an arm whose tuned config is C00 runs once (duplicate rule)."""
    return {a: tuple(dict.fromkeys([tuned[a], DEFAULT])) for a in TT.ARM_NAMES}


def plan(tuned, folds=FOLDS, seeds=SEEDS):
    """Seed-major (an interrupted run leaves complete seeds), the slow counterfactual arms first in each seed."""
    slow = lambda a: TT.ARMS[a].credit != "cf"
    cfg = configs_of(tuned)
    return [(a, c, f, s) for s in seeds for f in folds for a in sorted(TT.ARM_NAMES, key=slow) for c in cfg[a]]


def pairs(folds=FOLDS, seeds=SEEDS):
    return [(f, s) for s in seeds for f in folds]


# ── bundles ─────────────────────────────────────────────────────────────────────────────────────────────────
def heldout_bundles(fold, seed, setting, cfg, n=None):
    return B.fixed_bundles("eval", fold, seed, n or BUNDLES[setting], cfg, SETTINGS[setting]["starts"])


def world(setting):
    return S.SETTINGS[SETTINGS[setting]["world"]]


def require_open(root):
    if not (Path(root) / OPENED).exists():
        raise RuntimeError("the held-out runs are sealed: run `python confirm.py open --confirm-open ...` first")


# ── trained arms ────────────────────────────────────────────────────────────────────────────────────────────
def load_actor(arm, config, fold, seed, root, design):
    """The saved selected actor, its encoder's HistoryBank and OwnHistory, exactly as `ts_train.train` builds them."""
    d = CL.design_of(design)
    model, rec = X.load(fold, seed, TT.ROLLOUT_DEVICE, CL.enc_home(d))
    actor = AnnounceActor(True, TT.ARMS[arm].listens).to(TT.ROLLOUT_DEVICE)
    actor.configure_reliability(model)
    actor.load_state_dict(torch.load(CL.cell_dir(arm, config, fold, seed, root) / "actor.pt",
                                     map_location=TT.ROLLOUT_DEVICE, weights_only=True))
    bank = M.HistoryBank(model, cells.data.W, TT.ROLLOUT_DEVICE, h_zero=False)
    from eemarl.fusion.reliability import RecentError
    own = OwnHistory(model, cells.data.W, RecentError.from_actor(actor), TT.ROLLOUT_DEVICE)
    return actor, bank, own, rec


def eval_dir(name, fold, seed, root, config=None):
    p = Path(root) / "heldout" / name
    return (p / config if config else p) / fold / f"s{seed}"


def evaluate_cell(arm, config, fold, seed, device="cpu", root=ROOT, design=None, heartbeat=None, n=None):
    """`n`: bundles per setting (tests only)."""
    require_open(root)
    hb = heartbeat or (lambda **kw: None)
    st = CL.cell_status(arm, config, fold, seed, root, design, require_actor=True)
    if st != "complete":
        raise RuntimeError(f"{CL.name_of(arm, config, fold, seed)}: training cell is {st}")
    d = CL.design_of(design)
    r = paths.read_json(CL.cell_dir(arm, config, fold, seed, root) / "result.json")
    cfg, _ = cells.config()
    actor, bank, own, _ = load_actor(arm, config, fold, seed, root, d)
    hb(phase="rescore select", update=r["n_updates"])
    again = EV.summarise(EV.evaluate(actor, CL.score_bundles(fold, seed, d, cfg), bank, own, cfg,
                                     device=TT.ROLLOUT_DEVICE))
    if not MC.close(again, r["score"]):
        raise RuntimeError(f"{CL.name_of(arm, config, fold, seed)}: the reloaded actor does not reproduce its score")
    dest, final, hashes = eval_dir(arm, fold, seed, root, config), {}, {}
    for k in SETTINGS:
        hb(phase=f"heldout {k}", update=r["n_updates"])
        rows = EV.evaluate(actor, heldout_bundles(fold, seed, k, cfg, n), bank, own, cfg, world(k), TT.ROLLOUT_DEVICE, k)
        hashes[k] = MC.write_gz(dest / f"rows_{k}.json.gz", MC.pack(rows))
        final[k] = EV.summarise(rows)
    out = {"study": VERSION, "kind": "arm", "arm": arm, "config": config, "fold": fold, "seed": seed,
           "cell_identity_sha256": r["identity_sha256"], "actor_pt_sha256": r["actor_pt_sha256"],
           "rescore_matches": True, "final": final, "rows_sha256": hashes, "n": n,
           "bundles": {k: final[k]["bundles"] for k in final}, "label": LABEL, "stack": MC.run_stack(device),
           "code": code_sha()}
    paths.write_json(dest / "eval.json", out)
    hb(phase="done", update=r["n_updates"])
    return out


# ── references (no training) ────────────────────────────────────────────────────────────────────────────────
def play(policy, bundles, cfg, crules, setting=None):
    """One row per bundle. `policy(bundle_index, env) -> actions (A,)`. No observation is used, so no history."""
    rows = []
    for i, b in enumerate(bundles):
        env = FrontAdapter(cfg, crules, None).reset(b, None)
        while not env.done:
            env.step(np.asarray(policy(i, env), np.int64))
        rows.append(env.row({"setting": setting} if setting else None))
    return rows


def fixed(c):
    a = np.full(A, int(c), np.int64)
    return lambda i, env: a


def random_policy(seed, setting):
    """Uniform responses; one generator per bundle, so a bundle's draws do not depend on the others."""
    gens = {}
    tag = list(SETTINGS).index(setting)

    def pol(i, env):
        if i not in gens:
            gens[i] = np.random.default_rng([RANDOM_SEED, int(seed), tag, i])
        return gens[i].integers(0, NA, A)
    return pol


def policy_of(name, seed, setting):
    return random_policy(seed, setting) if name == "random" else fixed(CLASSES.index(name[len("fixed_"):]))


def best_fixed(fold, seed, cfg, design=None):
    """Each class on the cell's 240 fresh select bundles (primary world); highest (E1, P1), lower index on a tie."""
    sel = CL.score_bundles(fold, seed, CL.design_of(design), cfg)
    scores = [EV.summarise(play(fixed(c), sel, cfg, world(PRIMARY))) for c in range(NA)]
    table = {CLASSES[c]: {"E1": EV.value(s, "E1"), "P1": EV.value(s, "P1")} for c, s in enumerate(scores)}
    return choose_class(table), table


def choose_class(table):
    """{class: {E1, P1}} -> the class with the highest (E1, P1); the lower class index wins a tie."""
    k = lambda c: (table[CLASSES[c]]["E1"], table[CLASSES[c]]["P1"] if table[CLASSES[c]]["P1"] is not None else -np.inf)
    return CLASSES[max(range(NA), key=lambda c: (k(c), -c))]


def reference_cell(fold, seed, device="cpu", root=ROOT, design=None, heartbeat=None, n=None):
    require_open(root)
    hb = heartbeat or (lambda **kw: None)
    cfg, _ = cells.config()
    hb(phase="best fixed (select)", update=0)
    best, sel = best_fixed(fold, seed, cfg, design)
    dest, final, hashes = eval_dir("references", fold, seed, root), {}, {}
    for name in REFERENCES:
        final[name], hashes[name] = {}, {}
        for k in SETTINGS:
            hb(phase=f"{name} {k}", update=0)
            rows = play(policy_of(name, seed, k), heldout_bundles(fold, seed, k, cfg, n), cfg, world(k), k)
            hashes[name][k] = MC.write_gz(dest / f"rows_{name}_{k}.json.gz", MC.pack(rows))
            final[name][k] = EV.summarise(rows)
    out = {"study": VERSION, "kind": "references", "fold": fold, "seed": seed, "best_fixed": best,
           "best_fixed_select": sel, "final": final, "rows_sha256": hashes, "n": n, "label": LABEL,
           "stack": MC.run_stack(device), "code": code_sha()}
    paths.write_json(dest / "eval.json", out)
    hb(phase="done", update=0)
    return out


# ── status ──────────────────────────────────────────────────────────────────────────────────────────────────
def _rows_ok(rows, fold, seed, k, cfg, n):
    why = MC.check_rows(rows, heldout_bundles(fold, seed, k, cfg, n), world(k))
    return why


def eval_status(arm, config, fold, seed, root=ROOT, design=None, n=None, encoder_here=True):
    dest = eval_dir(arm, fold, seed, root, config)
    if not (dest / "eval.json").exists():
        return "missing"
    try:
        e = paths.read_json(dest / "eval.json")
        r = paths.read_json(CL.cell_dir(arm, config, fold, seed, root) / "result.json")
        if (e["arm"], e["config"], e["fold"], e["seed"], e["n"]) != (arm, config, fold, seed, n) \
                or e["cell_identity_sha256"] != r["identity_sha256"] or e["actor_pt_sha256"] != r["actor_pt_sha256"] \
                or e["code"] != code_sha() or not e["rescore_matches"]:
            return "invalid: evaluation of another cell or another code version"
        if encoder_here and CL.cell_status(arm, config, fold, seed, root, design) != "complete":
            return "invalid: training cell not complete"
        if set(e["final"]) != set(SETTINGS) or set(e["rows_sha256"]) != set(SETTINGS):
            return "invalid: not exactly the declared settings"
        cfg, _ = cells.config()
        for k in SETTINGS:
            if paths.sha_file(dest / f"rows_{k}.json.gz") != e["rows_sha256"][k]:
                return f"invalid: rows_{k} changed"
            rows = MC.unpack(MC.read_gz(dest / f"rows_{k}.json.gz"))
            why = _rows_ok(rows, fold, seed, k, cfg, n)
            if why:
                return f"invalid: {k}: {why}"
            if not MC.close(e["final"][k], EV.summarise(rows)):
                return f"invalid: {k}: stored summary differs from its rows"
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as ex:
        return f"invalid: malformed evaluation ({type(ex).__name__}: {ex})"
    return "complete"


def reference_status(fold, seed, root=ROOT, n=None):
    dest = eval_dir("references", fold, seed, root)
    if not (dest / "eval.json").exists():
        return "missing"
    try:
        e = paths.read_json(dest / "eval.json")
        if (e["fold"], e["seed"], e["n"]) != (fold, seed, n) or e["code"] != code_sha():
            return "invalid: references of another cell or another code version"
        if set(e["final"]) != set(REFERENCES) or e["best_fixed"] not in CLASSES:
            return "invalid: not exactly the declared references"
        if choose_class(e["best_fixed_select"]) != e["best_fixed"]:
            return "invalid: best fixed response does not follow the rule"
        cfg, _ = cells.config()
        for name in REFERENCES:
            if set(e["final"][name]) != set(SETTINGS):
                return "invalid: not exactly the declared settings"
            for k in SETTINGS:
                p = dest / f"rows_{name}_{k}.json.gz"
                if paths.sha_file(p) != e["rows_sha256"][name][k]:
                    return f"invalid: rows of {name} {k} changed"
                rows = MC.unpack(MC.read_gz(p))
                why = _rows_ok(rows, fold, seed, k, cfg, n)
                if why:
                    return f"invalid: {name} {k}: {why}"
                if not MC.close(e["final"][name][k], EV.summarise(rows)):
                    return f"invalid: {name} {k}: stored summary differs from its rows"
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as ex:
        return f"invalid: malformed references ({type(ex).__name__}: {ex})"
    return "complete"


# ── analysis (the frozen rule) ──────────────────────────────────────────────────────────────────────────────
def metric(summary, m):
    """A cell's endpoint value. cost_per_engaged = total executed cost / total engaged commands (section 8)."""
    if m == "cost_per_engaged":
        return CL.cost_per_engaged(summary)
    return EV.value(summary, m)


def load(root, tuned, folds=FOLDS, seeds=SEEDS, n=None, encoder_here=True, design=None):
    """{(arm, config, fold, seed): final}, {(fold, seed): references}; refuses if any planned evaluation is missing."""
    ev, ref, bad = {}, {}, []
    for a, c, f, s in plan(tuned, folds, seeds):
        st = eval_status(a, c, f, s, root, design, n, encoder_here)
        if st != "complete":
            bad.append(f"{a}/{c}/{f}/s{s}: {st}")
            continue
        ev[a, c, f, s] = paths.read_json(eval_dir(a, f, s, root, c) / "eval.json")["final"]
    for f, s in pairs(folds, seeds):
        st = reference_status(f, s, root, n)
        if st != "complete":
            bad.append(f"references/{f}/s{s}: {st}")
            continue
        ref[f, s] = paths.read_json(eval_dir("references", f, s, root) / "eval.json")
    return ev, ref, bad


def contrast(ev, x, y, m, setting, folds, seeds):
    """x, y: (arm, config). Paired by (fold, seed): multifront's analysis.paired."""
    val = lambda a, f, s: metric(ev[(*a, f, s)][setting], m)
    pairs_ = {f: [(val(x, f, s), val(y, f, s)) for s in seeds] for f in folds}
    if any(None in q for qs in pairs_.values() for q in qs):
        return None
    return MAN.paired({f: [u - v for u, v in qs] for f, qs in pairs_.items()})


def avg(xs):
    """Mean, or None if a value is undefined (e.g. a denial rate without any high request)."""
    xs = list(xs)
    return None if any(x is None for x in xs) else float(np.mean(xs))


def level(ev, a, m, setting, folds, seeds):
    """Mean of fold means of one arm (None if a cell's value is undefined)."""
    return avg(avg(metric(ev[(*a, f, s)][setting], m) for s in seeds) for f in folds)


def strict_level(ev, a, m, setting, folds, seeds):
    v = level(ev, a, m, setting, folds, seeds)
    if v is None:
        raise RuntimeError(f"{a} {m}: undefined in a decisive cell; the frozen rule cannot be applied")
    return v


def _sign(e):
    return 1.0 if e["better"] == "higher" else -1.0


def _guard(ev, x, y, g, folds, seeds):
    """Loss of the guard metric of x against y (positive = x worse; guard metrics are all 'higher is better')."""
    ly = strict_level(ev, y, g["metric"], PRIMARY, folds, seeds)
    loss = ly - strict_level(ev, x, g["metric"], PRIMARY, folds, seeds)
    return loss / ly if g["relative"] else loss


def decide(ev, tuned, crit=CRITERIA, folds=DECISIVE, seeds=SEEDS):
    p = crit["primary"]
    x, y = ((a, tuned[a]) for a in p["contrast"])
    out = {"contrast": [list(x), list(y)], "folds": list(folds), "endpoints": []}
    diffs = [contrast(ev, x, y, e["metric"], PRIMARY, folds, seeds) for e in p["endpoints"]]
    if None in diffs:
        raise RuntimeError("an endpoint is undefined in a decisive cell; the frozen rule cannot be applied")
    qs = MAN.holm([d["p_two_sided"] for d in diffs])
    text = []
    for e, d, q in zip(p["endpoints"], diffs, qs):
        sg, g = _sign(e), e["guard"]
        base = strict_level(ev, y, e["metric"], PRIMARY, folds, seeds)
        need = e["min_difference"] * (abs(base) if e["relative"] else 1.0)
        right = sum(sg * v > 0 for v in d["by_fold"].values())
        loss = _guard(ev, x, y, g, folds, seeds)
        checks = {"difference_reaches_minimum": sg * d["mean"] >= need,
                  "holm_p_below_0.05_right_sign": q < 0.05 and sg * d["mean"] > 0,
                  "all_decisive_folds_right_sign": right >= p["min_folds_right_sign"] and right == len(folds),
                  "guard_holds": loss <= g["max_loss"]}
        passed = all(checks.values())
        fam = []
        cs = [((ax, tuned[ax]), (ay, tuned[ay])) for ax, ay in (a["contrast"] for a in crit["attribution"])]
        cd = [contrast(ev, cx, cy, e["metric"], PRIMARY, folds, seeds) for cx, cy in cs]
        if None in cd:
            raise RuntimeError("an attribution contrast is undefined in a decisive cell")
        for a, (cx, cy), c, h in zip(crit["attribution"], cs, cd, MAN.holm([c["p_two_sided"] for c in cd])):
            ok = (h < 0.05 and sg * c["mean"] > 0 and sum(sg * v > 0 for v in c["by_fold"].values()) == len(folds)
                  and _guard(ev, cx, cy, g, folds, seeds) <= g["max_loss"])
            fam.append({**c, "about": a["about"], "contrast": [list(cx), list(cy)], "p_holm": h,
                        "guard_loss": _guard(ev, cx, cy, g, folds, seeds),
                        "decision": ("PASS" if ok else "FAIL") if passed else "not decided (this endpoint failed)"})
        out["endpoints"].append({**d, "metric": e["metric"], "better": e["better"], "minimum": need,
                                 "relative_minimum": e["relative"], "strict_IPPO_level": base, "p_holm": q,
                                 "guard_metric": g["metric"], "guard_loss": loss, "guard_relative": g["relative"],
                                 "guard_max_loss": g["max_loss"], "checks": checks, "pass": passed, "attribution": fam})
        if passed:
            critic = next(a for a in fam if a["about"] == "central critic")["decision"] == "PASS"
            text.append(crit["conclusions"]["passes_with_critic" if critic else "passes_critic_not_shown"]
                        .format(claim=e["claim"]))
        else:
            text.append(crit["conclusions"]["endpoint_fails"].format(claim=e["claim"]))
    out["conclusion"] = " ".join(text) if any(e["pass"] for e in out["endpoints"]) \
        else crit["conclusions"]["nothing_passes"]
    return out


TABLE = ("E1", "P1", "depth", "cost_per_engaged", "exposed", "cost_per_bundle", "joint_protection", "denial_rate")


def describe(ev, ref, tuned, folds=FOLDS, seeds=SEEDS):
    """Decides nothing: every setting, all five folds, tuned and C00 configs, contrasts with C00, references."""
    cfg = configs_of(tuned)
    p = CRITERIA["primary"]["contrast"]
    att = [a["contrast"] for a in CRITERIA["attribution"]]
    out = {}
    for k in SETTINGS:
        arms = {f"{a} {c}": {m: level(ev, (a, c), m, k, folds, seeds) for m in TABLE} for a in TT.ARM_NAMES for c in cfg[a]}
        by_fold = {f"{a} {tuned[a]}": {f: {m: level(ev, (a, tuned[a]), m, k, (f,), seeds) for m in ("E1", "P1", "depth",
                                                                                                    "cost_per_engaged")}
                                       for f in folds} for a in TT.ARM_NAMES}
        con = {}
        for which, cf in (("tuned", tuned), ("C00", {a: DEFAULT for a in TT.ARM_NAMES})):
            for xa, ya in [p] + att:
                con[f"{xa} - {ya} ({which})"] = {m: contrast(ev, (xa, cf[xa]), (ya, cf[ya]), m, k, folds, seeds)
                                                 for m in ("E1", "depth", "P1", "cost_per_engaged")}
        for a in TT.ARM_NAMES:
            if tuned[a] != DEFAULT:
                con[f"{a}: {tuned[a]} - C00 (tuning effect)"] = {
                    m: contrast(ev, (a, tuned[a]), (a, DEFAULT), m, k, folds, seeds)
                    for m in ("E1", "depth", "P1", "cost_per_engaged")}
        rl = lambda pick, m: avg(avg(metric(ref[f, s]["final"][pick(f, s)][k], m) for s in seeds) for f in folds)
        refs = {name: {m: rl(lambda f, s, nm=name: nm, m) for m in TABLE} for name in REFERENCES}
        refs["best_fixed"] = {m: rl(lambda f, s: "fixed_" + ref[f, s]["best_fixed"], m) for m in TABLE}
        out[k] = {"arms": arms, "by_fold": by_fold, "contrasts": con, "references": refs}
    out["best_fixed_chosen"] = {f"{f}/s{s}": ref[f, s]["best_fixed"] for f, s in pairs(folds, seeds)}
    return out


def compute(root, tuned, folds=FOLDS, seeds=SEEDS, n=None, encoder_here=True, design=None, decisive=DECISIVE):
    ev, ref, bad = load(root, tuned, folds, seeds, n, encoder_here, design)
    if bad:
        raise RuntimeError(f"{len(bad)} planned evaluations are not complete, e.g. {bad[:3]}")
    out = {"study": VERSION, "label": LABEL, "tuned": dict(tuned), "folds": list(folds), "seeds": list(seeds),
           "decisive_folds": list(decisive), "cells": len(ev), "references": len(ref), "criteria": CRITERIA,
           "analysis_code": code_sha(), "decision": decide(ev, tuned, folds=decisive, seeds=seeds),
           "descriptive": describe(ev, ref, tuned, folds, seeds)}
    import json
    return json.loads(json.dumps(paths._clean(out)))


def markdown(s):
    f = lambda v, d=3: "-" if v is None else f"{v:.{d}f}"
    g = lambda c, d=3: "-" if c is None else f"{c['mean']:+.{d}f} [{f(c['low'], d)}, {f(c['high'], d)}]"
    d = s["decision"]
    L = [f"# Tuning study 1.0: confirmation ({s['label']})", "",
         f"{s['cells']} evaluated training cells, {s['references']} reference cells; folds {', '.join(s['folds'])}, seeds "
         f"{s['seeds'][0]}-{s['seeds'][-1]}. Tuned configs: {s['tuned']}. Exploratory; new seeds give new draws, not new "
         "attacks. Intervals cover training randomness only.", "",
         f"## Family F1 (decides): {d['contrast'][0][0]} ({d['contrast'][0][1]}) - {d['contrast'][1][0]} "
         f"({d['contrast'][1][1]}), primary, decisive folds {', '.join(d['folds'])}", ""]
    for e in d["endpoints"]:
        n = 4 if e["metric"] in ("P1", "cost_per_engaged") else 3
        lost = f"{100 * e['guard_loss']:+.1f}%" if e["guard_relative"] else f"{e['guard_loss']:+.3f}"
        L += [f"### {e['metric']} ({e['better']} is better): **{'PASS' if e['pass'] else 'FAIL'}**", "",
              f"Difference {g(e, n)}, Holm p {f(e['p_holm'], 4)}; minimum {e['minimum']:.{n}f} "
              f"(strict_IPPO level {f(e['strict_IPPO_level'], n)}); guard: loss of {e['guard_metric']} {lost} "
              f"(max {e['guard_max_loss']})", "",
              "By fold: " + ", ".join(f"{k} {v:+.{n}f}" for k, v in e["by_fold"].items()), ""]
        L += [f"- {'yes' if v else 'NO'}: {k.replace('_', ' ')}" for k, v in e["checks"].items()] + [""]
        L += [f"- F2 {a['about']} ({a['contrast'][0][0]} - {a['contrast'][1][0]}): {g(a, n)}, Holm p "
              f"{f(a['p_holm'], 4)}: {a['decision']}" for a in e["attribution"]] + [""]
    L += [f"**Conclusion:** {d['conclusion']}", "", "## Descriptive (decides nothing; all five folds)", ""]
    for k, b in s["descriptive"].items():
        if k == "best_fixed_chosen":
            continue
        L += [f"### {k}", "", "| arm / reference | " + " | ".join(TABLE) + " |", "|---" * (len(TABLE) + 1) + "|"]
        L += [f"| {a} | " + " | ".join(f(r[m]) for m in TABLE) + " |" for a, r in {**b["arms"], **b["references"]}.items()]
        L += ["", "| contrast | E1 | depth | P1 | cost per engaged |", "|---|---|---|---|---|"]
        L += [f"| {n} | " + " | ".join(g(c[m], 4 if m in ("P1", "cost_per_engaged") else 3) for m in c) + " |"
              for n, c in b["contrasts"].items()] + [""]
    L += ["Best fixed response chosen per (fold, seed): " + ", ".join(f"{k} {v}" for k, v in
                                                                      s["descriptive"]["best_fixed_chosen"].items()), ""]
    return "\n".join(L) + "\n"
