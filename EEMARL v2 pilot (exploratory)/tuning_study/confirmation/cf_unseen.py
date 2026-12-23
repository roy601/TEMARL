# -*- coding: utf-8 -*-
"""Unseen-scenario check of the confirmation actors (UNSEEN_PROTOCOL.md; descriptive only, decides nothing).

CAM-LDS scenarios S4 (run "4") and S5 (run "5") are never in a multifront training, selection or evaluation bundle:
S4's target is an undefended zone (no P1), and S5 has only 3 commands (MIN_COMMANDS is 5). The history ENCODERS were
trained on their commands (multifront's encoder recipe adds the two unusable runs to encoder training), so they are
unseen by the POLICY only.

Each fold's held-out triples get one slot replaced:
  variant S4: (run 4, LAN held-out run, User held-out run)      S4 takes the DMZ slot (it passes the DMZ and LAN)
  variant S5: (DMZ held-out run, run 5, User held-out run)      S5 takes the LAN slot (its target is the LAN)
240 bundles per variant per (fold, seed), primary world, aligned starts (multifront's rule, zone visits only),
fresh uniforms (UNSEEN_SEED). The trained actors of the confirmation stage are only played, never changed.
This file changes nothing in cf_core.py, so the confirmation results and their verification stay as they are.
"""
from __future__ import annotations

import cf_core as CF  # first: sys.path, ts_common

import time
from pathlib import Path

import numpy as np

import mf_bundles as B
import mf_cell as MC
import mf_folds as MF
import ts_cell as CL
import ts_evaluate as EV
from bundles import Bundle, keyed_spec
from ts_common import VERSION, cells, paths

HERE = Path(__file__).resolve().parent
PROTOCOL = HERE / "UNSEEN_PROTOCOL.md"
ROOT = CL.RESULTS / "unseen"
FREEZE = ROOT / "UNSEEN_FREEZE.json"
UNSEEN_SEED = 75_000_000
N_BUNDLES = 240
VARIANTS = {"S4": ("4", 0), "S5": ("5", 1)}                      # run id, slot it replaces
SETTING = CF.PRIMARY
LABEL = ("unseen by the policy (never in a training or selection bundle); the encoders were trained on these "
         "commands; one recorded run each; descriptive only")


def code_sha():
    return paths.fingerprint({"core": CF.code_sha(), "unseen": paths.sha_lf(HERE / "cf_unseen.py"),
                              "protocol": paths.sha_lf(PROTOCOL)})


def require_freeze(root=ROOT):
    f = Path(root) / FREEZE.name
    if not f.exists():
        raise RuntimeError("UNSEEN_PROTOCOL.md is not frozen: the study owner runs `python unseen.py freeze` first")
    if paths.read_json(f)["code"] != code_sha():
        raise RuntimeError("cf_unseen.py, cf_core.py or UNSEEN_PROTOCOL.md changed after the freeze")


def triples(fold, variant):
    runs, (rid, slot) = MF.all_runs(), VARIANTS[variant]
    p = MF.parts(MF.fold_index(fold))["eval"]
    others = [[runs[r] for r in p[z]] for z in sorted(p)]
    others[slot] = [runs[rid]]
    out = [(a, b, c) for a in others[0] for b in others[1] for c in others[2]]
    for t in out:
        if not B.aligned_schedules(t):
            raise RuntimeError(f"{fold} {variant}: no aligned start for {[r['id'] for r in t]}")
    return out


def bundles(fold, seed, variant, cfg, n=N_BUNDLES):
    tri = triples(fold, variant)
    if n % len(tri):
        raise ValueError(f"{n} bundles cannot be divided over {len(tri)} triples")
    per, out, specs = n // len(tri), [], {}
    for ti, runs in enumerate(tri):
        ids, sched = [r["id"] for r in runs], B.aligned_schedules(runs)
        for k in range(per):
            off = sched[int((k + 0.5) * len(sched) / per)]
            for r in runs:
                if (r["id"], k) not in specs:
                    specs[r["id"], k] = keyed_spec(r, UNSEEN_SEED, seed, k, cfg)
            out.append(Bundle(tuple(specs[i, k] for i in ids), tuple(off),
                              {"fold": fold, "variant": variant, "runs": ids, "offsets": list(off), "triple": ti,
                               "repeat": k, "draw_seed": [UNSEEN_SEED, int(seed)]}))
    return out


def out_dir(name, fold, seed, root, config=None):
    p = Path(root) / name
    return (p / config if config else p) / fold / f"s{seed}"


# ── evaluation ──────────────────────────────────────────────────────────────────────────────────────────────
def evaluate_cell(arm, config, fold, seed, device="cpu", conf_root=CF.ROOT, root=ROOT, design=None, n=N_BUNDLES):
    require_freeze(root)
    st = CL.cell_status(arm, config, fold, seed, conf_root, design, require_actor=True)
    if st != "complete":
        raise RuntimeError(f"{CL.name_of(arm, config, fold, seed)}: training cell is {st}")
    d = CL.design_of(design)
    r = paths.read_json(CL.cell_dir(arm, config, fold, seed, conf_root) / "result.json")
    cfg, _ = cells.config()
    actor, bank, own, _ = CF.load_actor(arm, config, fold, seed, conf_root, d)
    again = EV.summarise(EV.evaluate(actor, CL.score_bundles(fold, seed, d, cfg), bank, own, cfg,
                                     device=CF.TT.ROLLOUT_DEVICE))
    if not MC.close(again, r["score"]):
        raise RuntimeError(f"{CL.name_of(arm, config, fold, seed)}: the reloaded actor does not reproduce its score")
    dest, hashes = out_dir(arm, fold, seed, root, config), {}
    for v in VARIANTS:
        rows = EV.evaluate(actor, bundles(fold, seed, v, cfg, n), bank, own, cfg, CF.world(SETTING),
                           CF.TT.ROLLOUT_DEVICE, v)
        hashes[v] = MC.write_gz(dest / f"rows_{v}.json.gz", MC.pack(rows))
    out = {"study": VERSION, "kind": "arm", "arm": arm, "config": config, "fold": fold, "seed": seed, "n": n,
           "cell_identity_sha256": r["identity_sha256"], "actor_pt_sha256": r["actor_pt_sha256"],
           "rows_sha256": hashes, "label": LABEL, "stack": MC.run_stack(device), "code": code_sha()}
    paths.write_json(dest / "eval.json", out)
    return out


def reference_cell(fold, seed, device="cpu", conf_root=CF.ROOT, root=ROOT, n=N_BUNDLES, conf_n=None):
    """Each fixed class and random responses; best fixed = the class the confirmation stage chose for (fold, seed).
    `conf_n`: bundles per setting of the confirmation references (tests only)."""
    require_freeze(root)
    if CF.reference_status(fold, seed, conf_root, conf_n) != "complete":
        raise RuntimeError(f"confirmation references {fold}/s{seed} are not complete")
    best = paths.read_json(CF.eval_dir("references", fold, seed, conf_root) / "eval.json")["best_fixed"]
    cfg, _ = cells.config()
    dest, hashes = out_dir("references", fold, seed, root), {}
    for name in CF.REFERENCES:
        hashes[name] = {}
        for v in VARIANTS:
            rows = CF.play(CF.policy_of(name, seed, SETTING), bundles(fold, seed, v, cfg, n), cfg, CF.world(SETTING), v)
            hashes[name][v] = MC.write_gz(dest / f"rows_{name}_{v}.json.gz", MC.pack(rows))
    out = {"study": VERSION, "kind": "references", "fold": fold, "seed": seed, "n": n, "best_fixed": best,
           "rows_sha256": hashes, "label": LABEL, "stack": MC.run_stack(device), "code": code_sha()}
    paths.write_json(dest / "eval.json", out)
    return out


# ── status ──────────────────────────────────────────────────────────────────────────────────────────────────
def _check(p, want_sha, fold, seed, v, cfg, n):
    if paths.sha_file(p) != want_sha:
        return f"{p.name} changed"
    rows = MC.unpack(MC.read_gz(p))
    return MC.check_rows(rows, bundles(fold, seed, v, cfg, n), CF.world(SETTING))


def eval_status(arm, config, fold, seed, conf_root=CF.ROOT, root=ROOT, n=N_BUNDLES):
    dest = out_dir(arm, fold, seed, root, config)
    if not (dest / "eval.json").exists():
        return "missing"
    try:
        e = paths.read_json(dest / "eval.json")
        r = paths.read_json(CL.cell_dir(arm, config, fold, seed, conf_root) / "result.json")
        if (e["arm"], e["config"], e["fold"], e["seed"], e["n"]) != (arm, config, fold, seed, n) \
                or e["cell_identity_sha256"] != r["identity_sha256"] or e["actor_pt_sha256"] != r["actor_pt_sha256"] \
                or e["code"] != code_sha() or set(e["rows_sha256"]) != set(VARIANTS):
            return "invalid: evaluation of another cell or code version"
        cfg, _ = cells.config()
        for v in VARIANTS:
            why = _check(dest / f"rows_{v}.json.gz", e["rows_sha256"][v], fold, seed, v, cfg, n)
            if why:
                return f"invalid: {v}: {why}"
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as ex:
        return f"invalid: malformed ({type(ex).__name__}: {ex})"
    return "complete"


def reference_status(fold, seed, root=ROOT, n=N_BUNDLES):
    dest = out_dir("references", fold, seed, root)
    if not (dest / "eval.json").exists():
        return "missing"
    try:
        e = paths.read_json(dest / "eval.json")
        if (e["fold"], e["seed"], e["n"]) != (fold, seed, n) or e["code"] != code_sha() \
                or set(e["rows_sha256"]) != set(CF.REFERENCES) or e["best_fixed"] not in CF.CLASSES:
            return "invalid: references of another cell or code version"
        cfg, _ = cells.config()
        for name in CF.REFERENCES:
            for v in VARIANTS:
                why = _check(dest / f"rows_{name}_{v}.json.gz", e["rows_sha256"][name][v], fold, seed, v, cfg, n)
                if why:
                    return f"invalid: {name} {v}: {why}"
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as ex:
        return f"invalid: malformed ({type(ex).__name__}: {ex})"
    return "complete"


# ── analysis (descriptive) ──────────────────────────────────────────────────────────────────────────────────
METRICS = ("unseen_E1", "unseen_depth", "unseen_exposed", "unseen_length", "unseen_P1", "others_E1", "others_P1")


def cell_metrics(rows, variant):
    """Means over bundles. unseen_*: the replaced stream only; others_*: the two known-family streams."""
    slot = VARIANTS[variant][1]
    u = [r["streams"][slot] for r in rows]
    o = [s for r in rows for i, s in enumerate(r["streams"]) if i != slot]
    oe = [s for s in o if s["p1"] > 0]
    mean = lambda xs: float(np.mean(xs)) if xs else None
    return {"unseen_E1": mean([s["dwell"] for s in u]), "unseen_depth": mean([s["depth"] for s in u]),
            "unseen_exposed": mean([s["exposed"] for s in u]), "unseen_length": mean([s["length"] for s in u]),
            "unseen_P1": mean([s["protected"] for s in u if s["p1"] > 0]),
            "others_E1": mean([s["dwell"] for s in o]), "others_P1": mean([s["protected"] for s in oe])}


def load(tuned, root=ROOT, n=N_BUNDLES, folds=CF.FOLDS, seeds=CF.SEEDS, conf_root=CF.ROOT):
    ev, ref, bad = {}, {}, []
    for a, c, f, s in CF.plan(tuned, folds, seeds):
        st = eval_status(a, c, f, s, conf_root, root, n)
        if st != "complete":
            bad.append(f"{a}/{c}/{f}/s{s}: {st}")
            continue
        d = out_dir(a, f, s, root, c)
        ev[a, c, f, s] = {v: cell_metrics(MC.unpack(MC.read_gz(d / f"rows_{v}.json.gz")), v) for v in VARIANTS}
    for f, s in CF.pairs(folds, seeds):
        st = reference_status(f, s, root, n)
        if st != "complete":
            bad.append(f"references/{f}/s{s}: {st}")
            continue
        d = out_dir("references", f, s, root)
        e = paths.read_json(d / "eval.json")
        ref[f, s] = {name: {v: cell_metrics(MC.unpack(MC.read_gz(d / f"rows_{name}_{v}.json.gz")), v) for v in VARIANTS}
                     for name in CF.REFERENCES}
        ref[f, s]["best_fixed"] = ref[f, s]["fixed_" + e["best_fixed"]]
    return ev, ref, bad


def compute(tuned, root=ROOT, n=N_BUNDLES, folds=CF.FOLDS, seeds=CF.SEEDS, conf_root=CF.ROOT):
    ev, ref, bad = load(tuned, root, n, folds, seeds, conf_root)
    if bad:
        raise RuntimeError(f"{len(bad)} planned evaluations are not complete, e.g. {bad[:3]}")
    cfgs = CF.configs_of(tuned)
    lv = lambda get: CF.avg(CF.avg(get(f, s) for s in seeds) for f in folds)
    out = {"study": VERSION, "label": LABEL, "tuned": dict(tuned), "folds": list(folds), "seeds": list(seeds),
           "bundles_per_variant": n, "code": code_sha(), "variants": {}}
    pairs = [tuple(CF.CRITERIA["primary"]["contrast"])] + [tuple(a["contrast"]) for a in CF.CRITERIA["attribution"]]
    for v in VARIANTS:
        arms = {f"{a} {c}": {m: lv(lambda f, s, a=a, c=c, m=m: ev[a, c, f, s][v][m]) for m in METRICS}
                for a in CF.TT.ARM_NAMES for c in cfgs[a]}
        refs = {name: {m: lv(lambda f, s, nm=name, m=m: ref[f, s][nm][v][m]) for m in METRICS}
                for name in list(CF.REFERENCES) + ["best_fixed"]}
        con = {}
        for xa, ya in pairs:
            x, y = (xa, tuned[xa]), (ya, tuned[ya])
            con[f"{xa} - {ya}"] = {}
            for m in METRICS:
                vals = {f: [(ev[(*x, f, s)][v][m], ev[(*y, f, s)][v][m]) for s in seeds] for f in folds}
                con[f"{xa} - {ya}"][m] = None if any(None in q for qs in vals.values() for q in qs) else \
                    CF.MAN.paired({f: [p - q for p, q in qs] for f, qs in vals.items()})
        out["variants"][v] = {"arms": arms, "references": refs, "contrasts": con}
    import json
    return json.loads(json.dumps(paths._clean(out)))


def markdown(s):
    f = lambda x, d=3: "-" if x is None else f"{x:.{d}f}"
    g = lambda c, d=3: "-" if c is None else f"{c['mean']:+.{d}f} [{f(c['low'], d)}, {f(c['high'], d)}]"
    L = ["# Unseen-scenario check of the confirmation actors (descriptive; decides nothing)", "",
         f"Label: {s['label']}.", "",
         f"Folds {', '.join(s['folds'])}, seeds {s['seeds'][0]}-{s['seeds'][-1]}, {s['bundles_per_variant']} bundles per "
         f"variant per cell, primary world. Tuned configs {s['tuned']}. S4: P1 undefined (its target zone has no "
         "honeypot), so unseen_P1 is '-'. unseen_length = commands of the unseen attack replayed before it ended.", ""]
    for v, b in s["variants"].items():
        L += [f"## {v} ({'run 4 in the DMZ slot' if v == 'S4' else 'run 5 in the LAN slot'})", "",
              "| arm / reference | " + " | ".join(METRICS) + " |", "|---" * (len(METRICS) + 1) + "|"]
        L += [f"| {a} | " + " | ".join(f(r[m]) for m in METRICS) + " |" for a, r in {**b["arms"], **b["references"]}.items()]
        L += ["", "| contrast (tuned configs) | " + " | ".join(METRICS) + " |", "|---" * (len(METRICS) + 1) + "|"]
        L += [f"| {n} | " + " | ".join(g(c[m]) for m in METRICS) + " |" for n, c in b["contrasts"].items()] + [""]
    return "\n".join(L) + "\n"


def write(tuned, root=ROOT, **kw):
    s = compute(tuned, root, **kw)
    paths.write_json(Path(root) / "UNSEEN.json", s)
    (Path(root) / "UNSEEN.md").write_text(markdown(s), encoding="utf-8", newline="\n")
    return s


def freeze(approved_on, root=ROOT):
    if not PROTOCOL.exists():
        raise SystemExit("UNSEEN_PROTOCOL.md missing")
    if (Path(root) / FREEZE.name).exists():
        raise SystemExit("already frozen")
    paths.write_json(Path(root) / FREEZE.name, {"approved_on": approved_on, "written": time.strftime("%Y-%m-%dT%H:%M:%S"),
                                                "protocol_sha256": paths.sha_lf(PROTOCOL), "code": code_sha()})
