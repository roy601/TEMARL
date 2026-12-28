# -*- coding: utf-8 -*-
"""EEMARL v3, Stage 3b: behaviour cloning of comparator (a), the strongest deployable rule (PLAN.md 6.7), and the
zone-standing addendum to Stage 1 (development data only).

Why (study owner's decision of 2026-12-28, after the Stage 4 0.2 pilot). Stage 3 cloned joint:predicted. Its E1 gap to
comparator (a) comes entirely from standing low_network decoys ('+low': a zone without a want answers low_network, so
the first command of an attack in a new zone is caught). A zone-by-zone check (development data, seeds 10-19, MF1 and
MF4) showed that a standing decoy in Admin never adds E1, P1 or depth and costs about +0.09 per engaged command. So:

  comparator (a) = joint:predicted_burn with standing low_network decoys in DMZ, LAN and User only
                   (A_NAME; E1, P1 and depth equal joint:predicted_burn+low, cost per engaged 0.79 -> 0.70)

and the Stage 4 0.3 warm start is a BC clone of this rule ("BC from the strongest deployable rule", PLAN 6.7).

What is new against Stage 3 (v3_stage3.py is not changed; its code identity is part of this file's):
  - teacher: an InfoJoint rule of any deployable predicted level (here predicted_burn) plus standing decoys in a set of
    zones (ZoneStanding; with every zone it is exactly v3_rules.Standing, tested). The features are Stage 3's, built
    on the base rule's wants (so the burn level's wants are the inputs, as for any teacher's level).
  - the rule branch also reads the honeypot's own zone (one-hot, 4 inputs; RULE_IDX_B = RULE_IDX + G_ME..): standing
    decoys in some zones only are a function of the zone. Everything else (values, DAgger, training data, scoring,
    gate) is Stage 3's.

Arm: bc_team_a (team scope, teacher A). Gate: within 2% of the teacher on every endpoint (Stage 3's gate).

  python v3_stage3b.py --addendum --workers 2     zone-standing addendum: every zone subset over the two bases,
                                                   seeds 10-19, into results/standing_zones/ (no training)
  python v3_stage3b.py --workers 10 [--tag pc2]   the 10 BC cells (seeds 10-14 x MF1, MF4) into results/stage3b[_tag]
  python v3_stage3b.py --smoke                    tiny cells into a temporary folder (deleted afterwards)
  python v3_stage3b.py --report [--tag pc2]       STAGE3B.md / STAGE3B.json (no simulation)
"""
from __future__ import annotations

import argparse
import hashlib
import itertools
import json
import shutil
import sys
import tempfile
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

import numpy as np

import v3_setup as V  # noqa: E402  first
import v3_stage3 as S3

VERSION = "EEMARL v3 stage 3b 0.1 (2026-12-28)"
HERE = V.HERE
DATASET = "camlds"
ARM = "bc_team_a"
SCOPE = "team"
A_BASE, A_ZONES = "joint:predicted_burn", (0, 1, 2)   # honeypot indices: 0 DMZ, 1 LAN, 2 User, 3 Admin
ZONE_SHORT = ("DMZ", "LAN", "User", "Admin")
SEEDS = (10, 11, 12, 13, 14)
ADDENDUM_BASES = ("joint:predicted", "joint:predicted_burn")
ADDENDUM_SEEDS = tuple(range(10, 20))
ADDENDUM_OUT = V.RESULTS / "standing_zones"
RULE_IDX_B = tuple(S3.RULE_IDX) + tuple(S3.G_ME + j for j in range(S3.N_AG))
RULE_DIM_B = len(RULE_IDX_B)                         # 60


def zone_name(base, zones):
    return f"{base}+low[{','.join(ZONE_SHORT[z] for z in sorted(zones))}]"


A_NAME = zone_name(A_BASE, A_ZONES)


def out_root(tag=""):
    return V.RESULTS / ("stage3b" + (f"_{tag}" if tag else ""))


def _sha_file(p):
    return hashlib.sha256(Path(p).read_bytes().replace(b"\r\n", b"\n")).hexdigest()


_LOADED = _sha_file(Path(__file__))


def code_identity():
    if _sha_file(Path(__file__)) != _LOADED:
        raise RuntimeError("v3_stage3b.py changed while this process was running. Restart it.")
    return V.world().paths.fingerprint({"stage3": S3.code_identity(), "stage3b": _LOADED, "version": VERSION})


# ── the rule ─────────────────────────────────────────────────────────────────────────────────────────────────────
class ZoneStanding:
    """Standing low_network decoys of a deployable rule in the given zones only (v3_rules.Standing with every zone)."""
    privileged = False

    def __init__(self, base, zones, a=1):
        if base.privileged:
            raise ValueError("standing decoys are defined for deployable rules only")
        self.base, self.zones, self.a = base, tuple(sorted(int(z) for z in zones)), int(a)
        self.name = f"{base.name}+low[{','.join(ZONE_SHORT[z] for z in self.zones)}]"

    def begin(self):
        self.base.begin()

    def observe(self, info):
        self.base.observe(info)

    def __call__(self, view):
        x = np.asarray(self.base(view), np.int64).copy()
        wants = self.base.wants(view)
        for i in self.zones:
            if i not in wants and x[i] == 0:
                x[i] = self.a
        return x


def make_rule(base, zones, fold):
    """env -> rule, for v3_headroom.play."""
    import v3_rules as R
    return lambda env: ZoneStanding(R.build(base, env, V.world().cfg, fold), zones)


# ── features with the zone-standing teacher ──────────────────────────────────────────────────────────────────────
class Features(S3.Features):
    """Stage 3's features on the base rule's wants; labels are the base rule's joint action with standing decoys in
    `zones` (a zone without a want whose action is ordinary answers low_network), exactly ZoneStanding."""

    def __init__(self, env, cfg, fold, base=A_BASE, zones=A_ZONES, scope=SCOPE):
        import v3_rules as R
        from v3_knowledge import BurnTracker
        w = V.world()
        if scope != "team":
            raise ValueError("Stage 3b is team scope only")
        if (w.E.N_AGENTS, w.C.N_SLOTS) != (S3.N_AG, S3.N_SLOTS):
            raise RuntimeError("the feature layout is for four honeypots and three attack slots")
        coord, level, price, standing = R.split_name(base)
        if not level.startswith("predicted") or level not in R.DEPLOYABLE_LEVELS or price or standing:
            raise ValueError("Stage 3b bases are <coordination>:predicted[_burn|_sum] (deployable, no price, no +low)")
        if coord == "independent":
            raise ValueError("Stage 3b clones joint rules (labels are the joint actions)")
        self.parts = R.parts_of(coord)
        self.zones = tuple(sorted(int(z) for z in zones))
        self.teacher_name, self.scope, self.fold = zone_name(base, self.zones), scope, fold
        self.rule = R.build(base, env, cfg, fold)
        self.proposal_labels = False
        self.burn_scope = "shared"
        self.burn = BurnTracker.of(env, cfg, self.burn_scope)
        self.score = env.score
        self.begin()

    def build(self, view):
        X, label, act = super().build(view)
        act = act.copy()
        for i in self.zones:                          # own block's "has a want" is the base rule's want of zone i
            if X[i, S3.O0 + S3.Z_WANT] < 0.5 and act[i] == 0:
                act[i] = 1
        return X, act.copy(), act


def make_features(env, cfg, fold):
    return Features(env, cfg, fold, A_BASE, A_ZONES, SCOPE)


# ── the actor: Stage 3's BCActor with the own zone in the rule branch ────────────────────────────────────────────
def make_actor(seed):
    torch = S3._torch()
    nn = torch.nn
    torch.manual_seed(int(seed))
    H, NA = S3.HIDDEN, S3.NA

    class BCActorB(nn.Module):
        """As v3_stage3's BCActor; the rule branch reads RULE_IDX_B (RULE_IDX + the own zone)."""

        def __init__(self):
            super().__init__()
            self.rule = nn.Sequential(nn.Linear(RULE_DIM_B, H), nn.ReLU(), nn.Linear(H, H), nn.ReLU(), nn.Linear(H, NA))
            self.slot = nn.Sequential(nn.Linear(S3.SLOT_DIM, S3.SLOT_HIDDEN), nn.ReLU(),
                                      nn.Linear(S3.SLOT_HIDDEN, S3.SLOT_HIDDEN), nn.ReLU())
            last = nn.Linear(H, NA)
            nn.init.zeros_(last.weight)
            nn.init.zeros_(last.bias)
            self.extra = nn.Sequential(nn.Linear(S3.S0 + S3.M_DIM + 2 * S3.SLOT_HIDDEN, H), nn.ReLU(), last)
            self.register_buffer("rule_idx", torch.tensor(RULE_IDX_B, dtype=torch.long))

        def bc_parameters(self):
            return list(self.rule.parameters())

        def extra_logits(self, x):
            B = x.shape[0]
            s = x[:, S3.S0:S3.M0].reshape(B, S3.N_SLOTS, S3.SLOT_DIM)
            p = s[..., S3.S_PRESENT:S3.S_PRESENT + 1]
            e = self.slot(s) * p
            mx = torch.where(p > 0, e, torch.full_like(e, -1e4)).max(1).values
            mx = torch.where(p.sum(1) > 0, mx, torch.zeros_like(mx))
            return self.extra(torch.cat([x[:, :S3.S0], x[:, S3.M0:], e.sum(1), mx], 1))

        def forward(self, x):
            return self.rule(x[:, self.rule_idx]) + self.extra_logits(x)

    return BCActorB()


weights_sha = S3.weights_sha
greedy = S3.greedy


class BCPolicy(S3.BCPolicy):
    """The 3b actor as a rule for v3_headroom.play (agreement counted against the zone-standing teacher)."""

    def __init__(self, env, cfg, fold, actor, chooser=None):
        self.f = make_features(env, cfg, fold)
        self.actor, self.name = actor, f"bc[{SCOPE}]<{A_NAME}"
        self.choose = chooser or (lambda X: greedy(self.actor, X))
        self.n = {"agent_ticks": 0, "agent_agree": 0, "ticks": 0, "joint_agree": 0}


# ── one cell ─────────────────────────────────────────────────────────────────────────────────────────────────────
def run_cell(fold, seed, out_dir, smoke=False):
    import v3_headroom as HR
    import v3_rules as R
    torch = S3._torch()
    t0 = time.time()
    w = V.world()
    rounds = S3.SMOKE["rounds"] if smoke else S3.ROUNDS
    per = S3.SMOKE["bundles"] if smoke else S3.BUNDLES_PER_ROUND
    epochs = S3.SMOKE["epochs"] if smoke else S3.EPOCHS
    ad = w.MA.FrontAdapter(w.cfg, w.crules)
    feats = make_features(ad.env, w.cfg, fold)
    source = w.B.TrainBundles(fold, int(seed), w.cfg, S3._NoBank(), 0.0)
    rng = np.random.default_rng(S3.MIX_SEED + int(seed))
    actor = make_actor(seed)
    opt = torch.optim.Adam(actor.bc_parameters(), lr=S3.LR)
    Xall, Yall, log = [], [], []
    for r in range(rounds):
        X, Y, c = S3.collect(feats, ad, source, per, None if r == 0 else actor, S3.BETAS[r], rng)
        Xall.append(X)
        Yall.append(Y)
        f = S3.fit(actor, opt, np.concatenate(Xall), np.concatenate(Yall), epochs[r], 1000 * int(seed) + r)
        log.append(dict(round=r, beta=S3.BETAS[r], **c, **f))
    bundles = (V.dev_bundles(fold, int(seed) + V.SCORE_OFFSET, S3.SMOKE["score_bundles"]) if smoke
               else V.score_bundles(fold, seed))
    HR._R = R
    rows_t, _, goals_t = HR.play(make_rule(A_BASE, A_ZONES, fold), bundles, fold)
    holder = {}

    def make(env):
        holder["p"] = BCPolicy(env, w.cfg, fold, actor)
        return holder["p"]

    rows_s, _, goals_s = HR.play(make, bundles, fold)
    n = holder["p"].n
    out_dir.mkdir(parents=True, exist_ok=True)
    torch.save(actor.state_dict(), out_dir / "actor.pt")
    keys = [[b.key.get("runs"), b.key.get("offsets")] for b in bundles]
    res = {"version": VERSION, "arm": ARM, "scope": SCOPE, "teacher": A_NAME, "fold": fold, "seed": int(seed),
           "smoke": bool(smoke), "student": HR.summary_of(rows_s), "teacher_summary": HR.summary_of(rows_t),
           "goal_commands": {"student": goals_s, "teacher": goals_t},
           "agreement": {"agent": n["agent_agree"] / n["agent_ticks"], "joint_executed": n["joint_agree"] / n["ticks"],
                         **n},
           "training": log, "weights_sha256": weights_sha(actor), "bundle_keys_sha256": w.paths.fingerprint(keys),
           "score_bundles": len(bundles), "code": code_identity(), "encoders": R.encoder_ids(),
           "torch": torch.__version__, "numpy": np.__version__, "seconds": time.time() - t0,
           "values": {"rounds": rounds, "betas": list(S3.BETAS[:rounds]), "bundles_per_round": per,
                      "epochs": list(epochs), "batch": S3.BATCH, "lr": S3.LR, "hidden": S3.HIDDEN,
                      "rule_inputs": RULE_DIM_B, "inputs": S3.DIM, "base": A_BASE, "zones": list(A_ZONES)}}
    (out_dir / "result.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    return res


def cell_dir(root, fold, seed):
    return Path(root) / "cells" / ARM / fold / f"s{seed}"


def _init_worker():
    V.load(DATASET)
    S3._torch()


def _job(job):
    fold, seed, out, smoke = job
    r = run_cell(fold, seed, Path(out), smoke)
    return fold, seed, r["seconds"], r["agreement"]["agent"]


def run_all(folds, seeds, workers, root, smoke=False):
    now, jobs = code_identity(), []
    for s in seeds:
        for f in folds:
            d = cell_dir(root, f, s)
            p = d / "result.json"
            if p.exists() and not smoke:
                if json.loads(p.read_text(encoding="utf-8")).get("code") == now and (d / "actor.pt").exists():
                    continue
            jobs.append((f, s, str(d), smoke))
    print(f"{len(jobs)} cells to run ({len(folds) * len(seeds) - len(jobs)} already done)", flush=True)
    t0 = time.time()
    if workers <= 1:
        for j in jobs:
            print(_job(j), f"{time.time() - t0:.0f}s", flush=True)
        return
    with ProcessPoolExecutor(max_workers=workers, initializer=_init_worker) as ex:
        futs = [ex.submit(_job, j) for j in jobs]
        for k, fu in enumerate(as_completed(futs), 1):
            f, s, sec, ag = fu.result()
            print(f"[{k}/{len(jobs)}] {ARM} {f} s{s}: {sec:.0f}s, agreement {ag:.4f} ({time.time() - t0:.0f}s)",
                  flush=True)


# ── report (the gate) ────────────────────────────────────────────────────────────────────────────────────────────
def report(root, folds=None, seeds=SEEDS):
    import v3_headroom as HR
    w = V.world()
    folds = tuple(folds or w.dev_folds)
    now = code_identity()
    out = {"version": VERSION, "written": time.strftime("%Y-%m-%dT%H:%M:%S"), "folds": folds, "seeds": list(seeds),
           "arm": ARM, "teacher": A_NAME, "gate": {"tolerance": S3.GATE_TOLERANCE}, "metrics": {}, "problems": []}
    cells = {}
    for f in folds:
        for s in seeds:
            p = cell_dir(root, f, s) / "result.json"
            if not p.exists():
                out["problems"].append(f"missing {f} s{s}")
                continue
            r = json.loads(p.read_text(encoding="utf-8"))
            if r["code"] != now:
                out["problems"].append(f"{f} s{s}: written with other code")
            j = ADDENDUM_OUT / "jobs" / f"{f}_s{s}.json"
            if j.exists():
                ref = json.loads(j.read_text(encoding="utf-8"))["rules"].get(A_NAME, {}).get("summary")
                if ref is not None and ref != r["teacher_summary"]:
                    out["problems"].append(f"{f} s{s}: the teacher differs from its addendum job")
            cells.setdefault(f, {})[s] = r
    passed = bool(cells)
    if cells:
        stu = {f: {s: c["student"] for s, c in v.items()} for f, v in cells.items()}
        tea = {f: {s: c["teacher_summary"] for s, c in v.items()} for f, v in cells.items()}
        flat = [c for v in cells.values() for c in v.values()]
        out["cells"] = len(flat)
        out["agreement"] = float(np.mean([c["agreement"]["agent"] for c in flat]))
        out["joint_agreement"] = float(np.mean([c["agreement"]["joint_executed"] for c in flat]))
        for m in S3.METRICS:
            ls, lt = HR.level(stu, m), HR.level(tea, m)
            rel = S3.BETTER[m] * (ls - lt) / abs(lt) if lt else None
            ok = rel is not None and rel >= -S3.GATE_TOLERANCE
            passed &= ok
            out["metrics"][m] = {"student": ls, "teacher": lt, "difference": HR.contrast(stu, tea, m),
                                 "relative_better": rel, "within": ok}
    out["gate"]["passed"] = bool(passed and out.get("cells") == len(folds) * len(seeds) and not out["problems"])
    root.mkdir(parents=True, exist_ok=True)
    (root / "STAGE3B.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    L = [f"# Stage 3b: behaviour cloning of comparator (a) (development data)", "",
         f"{VERSION}; written {out['written']}. Teacher `{A_NAME}`, team scope, folds {', '.join(folds)}, seeds "
         f"{seeds[0]}-{seeds[-1]}, the learners' own score bundles. Development data.", "",
         f"**Gate**: within {100 * S3.GATE_TOLERANCE:.0f}% of the teacher on every endpoint: "
         f"**{'PASS' if out['gate']['passed'] else 'FAIL'}**. Agreement {S3._f(out.get('agreement'), 4)}, joint "
         f"{S3._f(out.get('joint_agreement'), 4)}.", "",
         "| Endpoint | BC policy | Teacher | Relative (+ = better) | Within 2% |", "|---|---|---|---|---|"]
    for m, x in out["metrics"].items():
        rel = "–" if x["relative_better"] is None else f"{100 * x['relative_better']:+.2f}%"
        L.append(f"| {m} | {S3._f(x['student'])} | {S3._f(x['teacher'])} | {rel} | {'yes' if x['within'] else '**no**'} |")
    L += ["", "Problems: " + ("; ".join(out["problems"]) if out["problems"] else "none")]
    (root / "STAGE3B.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    return out


# ── zone-standing addendum to Stage 1 (no training) ──────────────────────────────────────────────────────────────
def subsets():
    return [c for k in range(0, S3.N_AG + 1) for c in itertools.combinations(range(S3.N_AG), k)]


def addendum_job(job):
    """Every zone subset over ADDENDUM_BASES on one (fold, seed)'s score bundles; checks: the empty subset equals the
    base rule's Stage 2 job and the full subset equals its '+low' Stage 2 job exactly."""
    import v3_headroom as HR
    import v3_rules as R
    fold, seed, out = job
    w = V.world()
    HR._R = R
    bundles = V.score_bundles(fold, seed)
    keys = w.paths.fingerprint([[b.key.get("runs"), b.key.get("offsets")] for b in bundles])
    st2 = json.loads((V.RESULTS / "stage2" / "camlds_camlds" / "jobs" / f"{fold}_s{seed}.json").read_text("utf-8"))
    rules, problems = {}, []
    if st2.get("bundle_keys_sha256") not in (None, keys):
        problems.append("score bundles differ from the Stage 2 job")
    for base in ADDENDUM_BASES:
        for z in subsets():
            rows, _, _ = HR.play(make_rule(base, z, fold), bundles, fold)
            rules[zone_name(base, z)] = {"summary": HR.summary_of(rows)}
        for z, ref in (((), base), (tuple(range(S3.N_AG)), base + "+low")):
            got = json.loads(json.dumps(rules[zone_name(base, z)]["summary"]))
            if ref in st2["rules"] and got != st2["rules"][ref]["summary"]:
                problems.append(f"{zone_name(base, z)} differs from Stage 2's {ref}")
    res = {"version": VERSION, "fold": fold, "seed": int(seed), "bundle_keys_sha256": keys, "rules": rules,
           "problems": problems, "code": code_identity()}
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    Path(out).write_text(json.dumps(res, indent=1), encoding="utf-8")
    return fold, seed, problems


def addendum(workers=2, folds=None, seeds=ADDENDUM_SEEDS):
    import v3_headroom as HR
    w = V.world()
    folds = tuple(folds or w.dev_folds)
    jobs = [(f, s, str(ADDENDUM_OUT / "jobs" / f"{f}_s{s}.json")) for f in folds for s in seeds]
    with ProcessPoolExecutor(max_workers=max(1, workers), initializer=_init_worker) as ex:
        for f, s, pr in ex.map(addendum_job, jobs):
            print(f"addendum {f} s{s}: {'PROBLEM ' + '; '.join(pr) if pr else 'ok'}", flush=True)
    per, problems = {}, []
    for f, s, p in jobs:
        j = json.loads(Path(p).read_text("utf-8"))
        problems += [f"{f} s{s}: {x}" for x in j["problems"]]
        for name, r in j["rules"].items():
            per.setdefault(name, {}).setdefault(f, {})[s] = r["summary"]
    lv = {n: {m: HR.level(x, m) for m in S3.METRICS} for n, x in per.items()}
    sets = {"10-14": tuple(s for s in seeds if s < 15), "15-19": tuple(s for s in seeds if s >= 15), "10-19": seeds}
    by = {k: {n: {m: HR.level({f: {s: x[f][s] for s in ss} for f in x}, m) for m in S3.METRICS}
              for n, x in per.items()} for k, ss in sets.items() if ss}
    out = {"version": VERSION, "written": time.strftime("%Y-%m-%dT%H:%M:%S"), "folds": folds, "seeds": list(seeds),
           "levels": by, "comparator_a": A_NAME, "problems": problems}
    (ADDENDUM_OUT / "STANDING_ZONES.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    L = ["# Stage 1 addendum: standing decoys by zone (development data)", "",
         f"{VERSION}; written {out['written']}. CAM-LDS, folds {', '.join(folds)}, the learners' own score bundles. "
         "Standing low_network decoys only in the listed zones (a zone without a want whose action is ordinary answers "
         "low_network). Empty list = the base rule; all four = the base rule's '+low' (both checked equal to Stage 2 "
         "exactly). Development data, not an independent evaluation.", ""]
    for k, d in by.items():
        L += [f"## Seeds {k}", "", "| Rule | E1 | P1 | depth | cost per engaged |", "|---|---|---|---|---|"]
        for n in per:
            L.append(f"| `{n}` | " + " | ".join(S3._f(d[n][m]) for m in S3.METRICS) + " |")
        L.append("")
    L += [f"Comparator (a), the study owner's decision of 2026-12-28: `{A_NAME}` (the highest E1 level ties "
          "joint:predicted_burn+low exactly; same P1 and depth, the lowest cost per engaged among the tied rules).", "",
          "Problems: " + ("; ".join(problems) if problems else "none")]
    (ADDENDUM_OUT / "STANDING_ZONES.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    return out


# ── smoke ────────────────────────────────────────────────────────────────────────────────────────────────────────
def smoke(folds=("MF1",), seeds=(10,)):
    tmp = Path(tempfile.mkdtemp(prefix="v3_stage3b_smoke_"))
    try:
        for f in folds:
            for s in seeds:
                r = run_cell(f, s, cell_dir(tmp, f, s), smoke=True)
                print(f"SMOKE {ARM} {f} s{s}: agreement {r['agreement']['agent']:.4f}, E1 student "
                      f"{S3._val(r['student'], 'E1'):.3f} teacher {S3._val(r['teacher_summary'], 'E1'):.3f}, "
                      f"{r['seconds']:.0f}s")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print("SMOKE PASS")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--workers", type=int, default=10)
    ap.add_argument("--tag", default="")
    ap.add_argument("--folds", nargs="*", default=None)
    ap.add_argument("--seeds", nargs="*", type=int, default=None)
    ap.add_argument("--smoke", action="store_true")
    ap.add_argument("--report", action="store_true")
    ap.add_argument("--addendum", action="store_true")
    a = ap.parse_args(argv)
    V.load(DATASET)
    S3._torch()
    w = V.world()
    if a.addendum:
        o = addendum(a.workers, a.folds, tuple(a.seeds or ADDENDUM_SEEDS))
        print(f"ADDENDUM written; problems: {o['problems'] or 'none'}")
        return 0 if not o["problems"] else 1
    if a.smoke:
        smoke()
        return 0
    root = out_root(a.tag)
    folds, seeds = tuple(a.folds or w.dev_folds), tuple(a.seeds or SEEDS)
    if not a.report:
        run_all(folds, seeds, a.workers, root)
    o = report(root, folds, seeds)
    print(f"STAGE3B gate {'PASS' if o['gate']['passed'] else 'FAIL'}; problems: {o['problems'] or 'none'}")
    return 0 if o["gate"]["passed"] else 2


if __name__ == "__main__":
    sys.exit(main())
