# -*- coding: utf-8 -*-
"""Stage 0 of COMMUNICATION_MAPPO_PLAN.md (EEMARL v2, exploratory): who gets the high slot, and how protection
was lost. Diagnosis only, no training. Nothing in concurrent/ or concurrent_training/ is edited.

  ArbitratedEnv   sim 0.2's ConcurrentEnv with ONLY `arbitrate` overridden. Rules:
                    normal         the simulator's own rotating zone-ID priority (super().arbitrate, unchanged)
                    goal_priority  privileged goal-priority heuristic (NOT an oracle and NOT an upper bound)
                    random         seeded uniform choice among the requesting zones (control)
                  The simulator's own `step` still receives the ORIGINAL proposals. So its counters, the adapter's
                  grant/denial feedback and the next observations follow the original request. Only the agents
                  that keep a high response change; the number of high responses is min(K, requests) under every
                  rule, and a losing request falls back to response 0, as in the simulator.
  DiagAdapter     concurrent_training's Adapter on an ArbitratedEnv, plus a compact trace of every command and tick
  diag_evaluate   evaluate.evaluate's greedy loop (same batching), with DiagAdapter; returns (rows, traces)
  check_trace     a saved trace re-checked against its bundle row, the episode specs and the simulator's rules
  classify        request outcomes and exposure at goal-threatening commands, lost-stream pathways, partner
                  events, slot use, slot denial-associated loss share (association only)

Goal-threatening command (the simulator's own progress rule in sim.py): the command's goal flag is true AND its
effective zone, after any pending redirect, is the stream's target. Goal progress grows exactly when such a
command is not engaged; DiagAdapter checks this on every command and stops with an error otherwise. Requesting or
getting a high response is not part of the definition.

Goal-priority ranking of the requesting zones (ties: the simulator's rotating order):
  1. a stream whose next command executes in that zone is goal-threatening (the best stream of the zone counts:
     same-zone streams count once);
  2. then that stream's goal progress;
  3. a zone whose streams are all non-threatening comes next; a request with no stream in the zone (for example a
     partner-only request) comes last.
Exposure is deliberately NOT used: a goal-threatening command of an already exposed stream still ranks first.
"""
from __future__ import annotations

import functools
import hashlib
import json
import math
import sys
from collections import defaultdict
from pathlib import Path
from typing import Callable, List, Optional, Sequence

import numpy as np
import torch

HERE = Path(__file__).resolve().parent
CT = HERE.parent / "concurrent_training"
for _p in (str(HERE), str(CT)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import common as C  # noqa: E402  (puts v.1 and the simulator on sys.path; the working folder becomes v.1)
import adapter as AD  # noqa: E402
import evaluate as EV  # noqa: E402
from eemarl.envs.rules import PRIMARY  # noqa: E402

S, E = C.S, C.E
A = E.N_AGENTS
HIGH = S.HIGH
RULES = ("normal", "goal_priority", "random")
RANDOM_SEED = 64_000_000
NO_STREAM = (-1, 0)                    # rank of a requesting zone without any stream


class ArbitratedEnv(S.ConcurrentEnv):
    def __init__(self, cfg, rules=S.PRIMARY_RULES, base_rules=PRIMARY, rule: str = "normal"):
        if rule not in RULES:
            raise ValueError(f"rule must be one of {RULES}")
        super().__init__(cfg, rules, base_rules)
        self.rule = rule
        self.random_key = None         # tuple of non-negative ints (DiagAdapter.reset); the random rule needs it
        self.last = None
        self.changed_decisions = 0

    def reset(self, specs, offsets):
        self.last = None
        self.changed_decisions = 0
        return super().reset(specs, offsets)

    @staticmethod
    def next_command(s):
        """(effective zone, goal-threatening) of the stream's next command, as step() will execute it."""
        t = s.t
        nz = s.pending if s.pending >= 0 else int(s.spec.positions[t])
        return nz, bool(s.spec.goal_cmd[t]) and nz == s.spec.target

    def zone_scores(self):
        """Agent -> (1, goal progress) if a stream's next command in its zone is goal-threatening, else (0, 0).
        The best stream of the zone counts. Agents whose zone has no stream are absent."""
        out = {}
        for s in self.active():
            nz, thr = self.next_command(s)
            ag = E.ZONE_AGENT.get(nz)
            if ag is None:
                continue
            sc = (1, int(s.progress)) if thr else (0, 0)
            if sc > out.get(ag, NO_STREAM):
                out[ag] = sc
        return out

    def arbitrate(self, proposed):
        base = super().arbitrate(proposed)
        acts = base
        if self.rule != "normal":
            acts = S.validated_actions(proposed)
            order = [(self.T + j) % A for j in range(A)]
            requests = [i for i in order if int(acts[i]) in HIGH]
            k = self.crules.k
            if len(requests) > k:
                if self.rule == "goal_priority":
                    sc = self.zone_scores()
                    ranked = sorted(requests, key=lambda i: (-sc.get(i, NO_STREAM)[0], -sc.get(i, NO_STREAM)[1],
                                                             order.index(i)))
                    winners = set(ranked[:k])
                else:
                    if self.random_key is None:
                        raise RuntimeError("the random rule needs random_key (DiagAdapter.reset sets it)")
                    rng = np.random.default_rng([RANDOM_SEED, *self.random_key, int(self.T)])
                    winners = {int(x) for x in rng.choice(np.array(sorted(requests)), size=k, replace=False)}
                for i in requests:
                    if i not in winners:
                        acts[i] = 0
        self.changed_decisions += int(not np.array_equal(acts, base))
        self.last = {"T": int(self.T), "base": [int(x) for x in base], "acts": [int(x) for x in acts]}
        return acts


# ── trace ────────────────────────────────────────────────────────────────────────────────────────────────

CMD_COLUMNS = ("slot", "T", "t", "pos", "nz", "target", "goal", "ag", "threat", "req", "granted", "prop", "d",
               "engaged", "exposed", "engagement_exposure", "burned_before", "progress_before", "progress_after", "followed", "wired",
               "capacity_block", "dead_end", "dead_end_exposure", "new_technique", "chain", "reward", "objective",
               "done")
COL = {c: i for i, c in enumerate(CMD_COLUMNS)}
TICK_COLUMNS = ("T", "proposed", "base", "executed", "changed", "use", "cost", "inputs_sha")
TCOL = {c: i for i, c in enumerate(TICK_COLUMNS)}
USE = ("threat", "command", "exposed_stream", "partner_only", "no_command")
HIGH_LIST = sorted(HIGH)


def random_key(cell_seed: int, bundle_key: dict):
    """Independent of batch size, bundle order and worker: the cell seed + a hash of the full bundle key."""
    raw = hashlib.sha256(json.dumps(bundle_key, sort_keys=True).encode("utf-8")).digest()
    return (int(cell_seed),) + tuple(int.from_bytes(raw[i:i + 4], "little") for i in range(0, 16, 4))


def inputs_digest(ad) -> str:
    """Fingerprint (48 bits) of the actor's pre-action arrays. The arrays themselves are too large to keep for
    every tick; a deterministic replay regenerates them and must give the same fingerprint."""
    h = hashlib.sha256()
    for x in (ad.local, ad.h, ad.mask, ad.sighted, ad.recent):
        h.update(np.ascontiguousarray(x, np.float32).tobytes())
    return h.hexdigest()[:12]


class DiagAdapter(AD.Adapter):
    def __init__(self, cfg, crules=S.PRIMARY_RULES, recent_fn=None, base_rules=PRIMARY, rule: str = "normal",
                 cell_seed: int = 0, max_steps: int = C.MAX_STEPS):
        super().__init__(cfg, crules, recent_fn, base_rules, max_steps)
        self.env = ArbitratedEnv(cfg, crules, base_rules, rule)
        self.rule, self.cell_seed = rule, int(cell_seed)
        self.cmds, self.ticks = [], []

    def reset(self, bundle, tables=None, borrowed=None):
        self.env.random_key = random_key(self.cell_seed, bundle.key)
        self.cmds, self.ticks = [], []
        return super().reset(bundle, tables, borrowed)

    def step(self, actions):
        env = self.env
        if self.done:
            raise RuntimeError("step() on a finished bundle; call reset()")
        digest = inputs_digest(self)                     # the arrays the actor used for this tick
        T = int(env.T)
        slot = {s.key: k for k, s in enumerate(env.streams)}
        pre = {}
        for s in env.active():
            nz, thr = env.next_command(s)
            pre[s.key] = (s.t, nz, thr, bool(s.burned), int(s.progress), s.st["capacity_blocks"], s.st["dead_ends"],
                          s.st["dead_end_exposures"])
        r, done, info, n_cmd = super().step(actions)
        prop, exe = [int(x) for x in info["proposed"]], [int(x) for x in info["executed"]]
        if env.last is None or env.last["T"] != T or env.last["acts"] != exe:
            raise RuntimeError("the arbitration record does not match the executed responses")
        recs = info["streams"]
        if set(pre) != {x["s"] for x in recs}:
            raise RuntimeError("the active streams changed inside the tick")
        streams = {s.key: s for s in env.streams}
        for x in recs:
            key = x["s"]
            s = streams[key]
            t, nz, thr, burned, prog, cb, de, dx = pre[key]
            if x["t"] != t or x["nz"] != nz:
                raise RuntimeError(f"{key}: expected zone {nz} at command {t}, the simulator executed zone "
                                   f"{x['nz']} at command {x['t']}")
            if s.progress - prog != int(thr and not x["engaged"]):
                raise RuntimeError(f"{key}: goal progress disagrees with the goal-threatening definition at "
                                   f"command {t}")
            ag = -1 if x["ag"] is None else int(x["ag"])
            rho = self.cfg.efficacy * env.score(x["labels"], x["d"]) if ag >= 0 and not burned else 0.0
            eng_exp = bool(x["engaged"]) and s.spec.u[E.U_BURN, t] < self.cfg.beta * (1.0 - rho)
            row = {"slot": slot[key], "T": T, "t": t, "pos": int(s.spec.positions[t]), "nz": nz,
                   "target": int(s.spec.target), "goal": int(bool(s.spec.goal_cmd[t])), "ag": ag, "threat": int(thr),
                   "req": int(ag >= 0 and prop[ag] in HIGH), "granted": int(ag >= 0 and exe[ag] in HIGH),
                   "prop": prop[ag] if ag >= 0 else -1, "d": int(x["d"]), "engaged": int(x["engaged"]),
                   "exposed": int(x["exposed"]), "engagement_exposure": int(eng_exp), "burned_before": int(burned), "progress_before": prog,
                   "progress_after": int(s.progress), "followed": int(x["followed"]), "wired": int(x["wired"]),
                   "capacity_block": s.st["capacity_blocks"] - cb, "dead_end": s.st["dead_ends"] - de,
                   "dead_end_exposure": s.st["dead_end_exposures"] - dx, "new_technique": int(x["new_technique"]),
                   "chain": int(x["chain"]), "reward": float(x["reward"]), "objective": int(s.objective),
                   "done": int(s.done)}
            self.cmds.append([row[c] for c in CMD_COLUMNS])
        self.ticks.append([T, prop, env.last["base"], exe, int(env.last["base"] != exe),
                           slot_use(self.cmds[-len(recs):], exe), float(info["cost"]), digest])
        return r, done, info, n_cmd

    def trace(self) -> dict:
        if not self.done:
            raise RuntimeError("trace() of an unfinished bundle")
        return {"key": dict(self.bundle.key), "rule": self.rule, "goal_steps": int(self.cfg.goal_steps),
                "streams": [{"slot": k, "run": s.key, "p1": int(bool(s.spec.p1)), "objective": int(s.objective),
                             "progress": int(s.progress), "horizon": int(s.spec.horizon)}
                            for k, s in enumerate(self.env.streams)],
                "changed_decisions": int(self.env.changed_decisions), "cmds": self.cmds, "ticks": self.ticks}


def slot_use(tick_cmds, exe):
    """Per agent: -1 (no high executed) or the index in USE of what its executed high response met this tick."""
    out = []
    for i, z in enumerate(E.AGENT_ZONE):
        if exe[i] not in HIGH:
            out.append(-1)
            continue
        here = [c for c in tick_cmds if c[COL["nz"]] == z]
        if any(c[COL["threat"]] for c in here):
            out.append(0)                                # a goal-threatening command in the zone
        elif any(not c[COL["burned_before"]] for c in here):
            out.append(1)                                # a command of an unexposed stream, not goal-threatening
        elif here:
            out.append(2)                                # only commands of already exposed streams
        elif any(c[COL["wired"]] == z for c in tick_cmds):
            out.append(3)                                # no command; the zone took a partner handoff
        else:
            out.append(4)                                # no command and no handoff
    return out


@torch.no_grad()
def diag_evaluate(actor, bundles: Sequence, bank, cfg, crules=S.PRIMARY_RULES, device="cpu",
                  policy: Optional[Callable] = None, setting: Optional[str] = None, batch: int = EV.BATCH,
                  base_rules=PRIMARY, rule: str = "normal", cell_seed: int = 0):
    """evaluate.evaluate with DiagAdapter (same greedy argmax, same batches of 128 bundles). Returns
    (rows, traces) in bundle order. Under the normal rule the rows equal evaluate.evaluate's (tested)."""
    if (actor is None) == (policy is None):
        raise ValueError("give exactly one of actor or policy")
    recent_fn = None
    if actor is not None:
        actor.eval()
        if actor.needs_recent:
            from eemarl.fusion.reliability import RecentError
            recent_fn = RecentError.from_actor(actor)
    rows, traces = [], []
    for start in range(0, len(bundles), batch):
        chunk = bundles[start:start + batch]
        envs = []
        for b in chunk:
            e = DiagAdapter(cfg, crules, recent_fn, base_rules, rule=rule, cell_seed=cell_seed)
            tables = [bank.table(sp) for sp in b.specs] if bank is not None else None
            e.reset(b, tables, [False] * len(b.specs))
            envs.append(e)
        live = [i for i, e in enumerate(envs) if not e.done]
        while live:
            if actor is not None:
                L, H, Mk, Sg, R = EV.actor_tensors([envs[i] for i in live], device)
                acts = actor(L, H, Mk, Sg, recent=R).argmax(-1).cpu().numpy().reshape(len(live), A)
            else:
                acts = [policy(envs[i]) for i in live]
            for j, i in enumerate(live):
                envs[i].step(np.asarray(acts[j], np.int64))
            live = [i for i in live if not envs[i].done]
        extra = {"setting": setting} if setting is not None else None
        rows += [e.row(extra) for e in envs]
        traces += [e.trace() for e in envs]
    return rows, traces


# ── independent check of a saved trace ──────────────────────────────────────────────────────────────────

@functools.lru_cache(maxsize=8)
def _reference(cfg, crules, base_rules):
    """A plain simulator used only for its response scores, costs and rules."""
    return S.ConcurrentEnv(cfg, crules, base_rules)


def normal_arbitration(proposed, T, k):
    acts = list(proposed)
    requests = [i for i in [(T + j) % A for j in range(A)] if acts[i] in HIGH]
    for i in requests[k:]:
        acts[i] = 0
    return acts


def check_trace(tr, row, bundle, cfg, crules=S.PRIMARY_RULES, base_rules=PRIMARY):
    """None if a saved trace agrees with (a) its bundle row, (b) the bundle's own episode specs and uniforms and
    (c) the simulator's rules for zones, engagement, exposure, progress, depth, chains, reward, costs, budget and
    termination; otherwise the first disagreement. Partner events are checked against each tick's executed
    responses and the partner capacity (which lure needed a partner, whether one existed, whether all were full);
    only the choice among several open partners (a rotating order plus a uniform) is not re-drawn."""
    ref = _reference(cfg, crules, base_rules)
    R, k, gs = ref.rules, crules.k, int(cfg.goal_steps)
    specs = bundle.specs
    if tr["goal_steps"] != gs or len(tr["streams"]) != len(specs) or len(row["streams"]) != len(specs):
        return "trace does not describe this bundle"
    ticks = tr["ticks"]
    Ts = [x[0] for x in ticks]
    if Ts != sorted(set(Ts)) or len(ticks) != row["ticks"] or len(ticks) != row["env_ticks"]:
        return "tick list disagrees with the row"
    by_T = {x[0]: x for x in ticks}
    tot = {"req": 0, "den": 0, "hi": 0, "changed": 0, "cost": 0.0}
    for T, prop, base, exe, changed, use, cost, digest in ticks:
        p, b, x = np.asarray(prop), np.asarray(base), np.asarray(exe)
        if p.shape != (A,) or b.shape != (A,) or x.shape != (A,) or not isinstance(digest, str) or len(digest) != 12:
            return f"tick {T}: malformed record"
        rq, hi = np.isin(p, HIGH_LIST), np.isin(x, HIGH_LIST)
        if ((x != p) & ~(rq & (x == 0))).any() or int(hi.sum()) != min(k, int(rq.sum())):
            return f"tick {T}: executed responses are not the proposals with denied requests set to 0"
        if list(base) != normal_arbitration(prop, T, k):
            return f"tick {T}: normal-rule record is not the simulator's rotating priority"
        if changed != int(list(base) != list(exe)):
            return f"tick {T}: changed flag disagrees with the responses"
        if not math.isclose(cost, float(ref.costs[x].sum()), abs_tol=1e-9):
            return f"tick {T}: cost disagrees with the executed responses"
        tot["req"] += int(rq.sum())
        tot["den"] += int((rq & ~hi).sum())
        tot["hi"] += int(hi.sum())
        tot["changed"] += changed
        tot["cost"] += cost
    if (tot["req"], tot["den"], tot["hi"], tot["hi"]) != (row["high_requests"], row["denials"], row["grants"],
                                                          row["env_high_executed"]) \
            or tot["changed"] != tr["changed_decisions"] or not math.isclose(tot["cost"], row["env_cost"], abs_tol=1e-7):
        return "request, grant, denial or cost totals disagree with the row"
    cmds = tr["cmds"]
    if len(cmds) != row["commands"] or any(len(c) != len(CMD_COLUMNS) for c in cmds):
        return "command count disagrees with the row"
    for T, x in by_T.items():
        here = [c for c in cmds if c[COL["T"]] == T]
        if not here or x[TCOL["use"]] != slot_use(here, x[TCOL["executed"]]):
            return f"tick {T}: slot use disagrees with the commands"
    for slot, (spec, srow, srec) in enumerate(zip(specs, row["streams"], tr["streams"])):
        cs = sorted((c for c in cmds if c[COL["slot"]] == slot), key=lambda c: c[COL["t"]])
        if [c[COL["t"]] for c in cs] != list(range(len(cs))) or not cs:
            return f"slot {slot}: commands are not consecutive"
        if srec["slot"] != slot or srec["run"] != spec.run_id or srec["horizon"] != spec.horizon \
                or srec["p1"] != int(bool(spec.p1)) or srow["run"] != spec.run_id:
            return f"slot {slot}: stream record disagrees with the episode spec"
        depth, burned, progress, prev = set(), False, 0, None
        n = {"dwell": 0, "redirects": 0, "redirects_engaged": 0, "lure_chains": 0, "handoffs_reserved": 0,
             "dead_ends": 0, "capacity_blocks": 0, "dead_end_exposures": 0, "lure_engagements": 0,
             "terminal_lures": 0, "exposed_lures": 0, "undefended_commands": 0, "reward": 0.0}
        for i, c in enumerate(cs):
            g = {col: c[COL[col]] for col in CMD_COLUMNS}
            t = g["t"]
            where = f"slot {slot} command {t}"
            tick = by_T.get(g["T"])
            if tick is None or g["T"] != bundle.offsets[slot] + t:
                return f"{where}: tick index disagrees with the stream's offset"
            if (g["pos"], g["target"], g["goal"]) != (int(spec.positions[t]), int(spec.target),
                                                      int(bool(spec.goal_cmd[t]))):
                return f"{where}: recorded zone, target or goal flag disagrees with the episode spec"
            redirected = prev is not None and prev["wired"] >= 0
            if g["followed"] != int(redirected) or g["nz"] != (prev["wired"] if redirected else g["pos"]):
                return f"{where}: executed zone disagrees with the recorded zone and the redirect"
            ag = E.ZONE_AGENT.get(g["nz"], -1)
            if g["ag"] != ag or g["threat"] != int(bool(g["goal"]) and g["nz"] == g["target"]):
                return f"{where}: defending agent or goal-threatening flag is wrong"
            prop, exe = tick[TCOL["proposed"]], tick[TCOL["executed"]]
            want = (prop[ag], exe[ag], int(prop[ag] in HIGH), int(exe[ag] in HIGH)) if ag >= 0 else (-1, E.NULL, 0, 0)
            if (g["prop"], g["d"], g["req"], g["granted"]) != want:
                return f"{where}: request, grant or response disagrees with the tick record"
            if (g["burned_before"], g["progress_before"]) != (int(burned), progress):
                return f"{where}: exposure or progress does not continue from the previous command"
            labels, u = spec.commands[t], spec.u[:, t]
            rho = cfg.efficacy * ref.score(labels, g["d"]) if ag >= 0 and not burned else 0.0
            engaged = ag >= 0 and not burned and u[E.U_ENGAGE] < rho
            eng_exposed = engaged and u[E.U_BURN] < cfg.beta * (1.0 - rho)
            lure = engaged and g["d"] in S.LURES
            terminal = t + 1 >= spec.horizon
            if g["engaged"] != int(engaged) or g["engagement_exposure"] != int(eng_exposed):
                return f"{where}: engagement or its exposure disagrees with the uniforms and response scores"
            if (g["dead_end"] or g["capacity_block"] or g["wired"] >= 0) and not lure:
                return f"{where}: partner event without an engaged lure"
            if g["capacity_block"] and not g["dead_end"]:
                return f"{where}: capacity block that is not a dead end"
            if g["wired"] >= 0 and (eng_exposed or terminal or g["dead_end"] or g["wired"] == g["nz"]
                                    or g["wired"] not in E.ZONE_AGENT
                                    or exe[E.ZONE_AGENT[g["wired"]]] not in HIGH):
                return f"{where}: handoff to a zone that cannot take it"
            dx = bool(g["dead_end"]) and u[E.U_DEAD] < R.dead_end_exposure
            if g["dead_end_exposure"] != int(dx) or g["exposed"] != int(eng_exposed or dx):
                return f"{where}: exposure disagrees with the uniforms"
            new = engaged and bool(set(labels) - depth)
            chain = engaged and redirected and g["d"] in HIGH
            if g["new_technique"] != int(new) or g["chain"] != int(chain):
                return f"{where}: new technique or chain is wrong"
            progress += int(bool(g["threat"]) and not engaged)
            if g["progress_after"] != progress:
                return f"{where}: goal progress is wrong"
            rew = float(engaged)
            if cfg.reward == "proposal":
                rew += cfg.depth_bonus * float(new) - cfg.exposure_penalty * float(g["exposed"])
            rew += R.chain_bonus * float(chain)
            if not math.isclose(g["reward"], rew, abs_tol=1e-9):
                return f"{where}: reward disagrees with its components"
            last = i == len(cs) - 1
            if g["done"] != int(last) or g["objective"] != int(last and progress >= gs) \
                    or (not last and progress >= gs) or (last and progress < gs and len(cs) != spec.horizon):
                return f"{where}: termination is wrong"
            if engaged:
                depth.update(labels)
            burned = burned or bool(g["exposed"])
            n["dwell"] += int(engaged)
            n["redirects"] += int(redirected)
            n["redirects_engaged"] += int(redirected and engaged)
            n["lure_chains"] += int(chain)
            n["handoffs_reserved"] += int(g["wired"] >= 0)
            n["dead_ends"] += g["dead_end"]
            n["capacity_blocks"] += g["capacity_block"]
            n["dead_end_exposures"] += g["dead_end_exposure"]
            n["lure_engagements"] += int(lure)
            n["terminal_lures"] += int(lure and terminal)
            n["exposed_lures"] += int(lure and eng_exposed)
            n["undefended_commands"] += int(ag < 0)
            n["reward"] += rew
            prev = g
        if (srec["progress"], srec["objective"]) != (progress, int(progress >= gs)):
            return f"slot {slot}: stream record disagrees with its commands"
        want = dict(n, length=len(cs), depth=len(depth), exposed=int(burned), goal_progress=progress,
                    protected=int(progress < gs), completed=1)
        for key, v in want.items():
            if not math.isclose(float(srow[key]), float(v), abs_tol=1e-7):
                return f"slot {slot}: row field {key} = {srow[key]} but the trace gives {v}"
    return check_partners(cmds, by_T, specs, crules.partner_capacity)


def check_partners(cmds, by_T, specs, capacity):
    """Per tick: a terminal or engagement-exposed lure never takes a partner and is a dead end only if no other zone
    executes high; any other engaged lure takes an open partner, or is a dead end that is a capacity block exactly
    when partners existed and every one of them was full; no partner zone takes more than its capacity."""
    for T, x in by_T.items():
        exe = x[TCOL["executed"]]
        here = [c for c in cmds if c[COL["T"]] == T]
        used = defaultdict(int)
        for c in here:
            if c[COL["wired"]] >= 0:
                used[c[COL["wired"]]] += 1
        if any(v > capacity for v in used.values()):
            return f"tick {T}: a partner zone took more handoffs than its capacity"
        for c in here:
            if not (c[COL["engaged"]] and c[COL["d"]] in S.LURES):
                continue
            where = f"tick {T} slot {c[COL['slot']]}"
            partners = [z for z in E.AGENT_ZONE if z != c[COL["nz"]] and exe[E.ZONE_AGENT[z]] in HIGH]
            if c[COL["t"]] + 1 >= specs[c[COL["slot"]]].horizon or c[COL["engagement_exposure"]]:
                if c[COL["wired"]] >= 0 or c[COL["capacity_block"]] or c[COL["dead_end"]] != int(not partners):
                    return f"{where}: a lure that needed no handoff has a wrong partner event"
            elif c[COL["wired"]] < 0:
                full = all(used[z] >= capacity for z in partners)
                if not c[COL["dead_end"]] or c[COL["capacity_block"]] != int(bool(partners)) or not full:
                    return f"{where}: a lure without a handoff although a partner zone was open"
    return None


# ── classification (association only) ───────────────────────────────────────────────────────────────────

OUTCOMES = ("D_fail", "D_success", "N_fail", "N_success", "G_fail", "G_success")
EVENTS = OUTCOMES + ("U", "exposed", "D_fail_exposed", "N_fail_exposed", "G_fail_exposed")
PATHWAYS = ("D_fail", "N_fail", "G_fail", "X", "U", "multiple")
PARTNER = ("handoffs", "redirects", "redirects_engaged", "chains", "capacity_blocks", "missing_partner",
           "redirect_not_engaged", "dead_end_no_handoff_needed", "dead_end_exposures")
COUNTS = ("bundles", "streams", "eligible", "lost", "lost_with_D_fail", "lost_with_D_fail_unexposed",
          "eligible_with_threat", "partner_event_streams", "partner_failure_streams", "lost_partner_event",
          "lost_partner_failure", "ticks", "high_requests", "denials", "executed_high", "changed_decisions",
          "bundles_with_changes")


def request_outcome(c):
    """Request outcome at a defended command, separate from exposure: G granted high, D requested high and was
    denied, N did not request high; _success if engaged, _fail if not. None for an undefended zone."""
    if c[COL["ag"]] < 0:
        return None
    kind = "G" if c[COL["granted"]] else ("D" if c[COL["req"]] else "N")
    return kind + ("_success" if c[COL["engaged"]] else "_fail")


def command_class(c) -> str:
    """Diagnostic pathway class of a goal-threatening command (one label): U undefended zone; X the stream was
    already exposed (no response could engage it); otherwise the request outcome. The request outcome of an exposed
    command is still counted in the events (D_fail_exposed, ...) and in the declared share."""
    if c[COL["ag"]] < 0:
        return "U"
    if c[COL["burned_before"]]:
        return "X"
    return request_outcome(c)


def partner_events(c, horizon):
    """Partner categories of one command. A dead end of a terminal or already exposed lure needed no handoff and
    is not a failure; a capacity block, a nonterminal unexposed lure without any partner zone, and a redirected
    command that was not engaged are failures."""
    out = dict.fromkeys(PARTNER, 0)
    out["handoffs"] = int(c[COL["wired"]] >= 0)
    out["redirects"] = c[COL["followed"]]
    out["redirects_engaged"] = int(c[COL["followed"]] and c[COL["engaged"]])
    out["redirect_not_engaged"] = int(c[COL["followed"]] and not c[COL["engaged"]])
    out["chains"] = c[COL["chain"]]
    out["dead_end_exposures"] = c[COL["dead_end_exposure"]]
    if c[COL["dead_end"]]:
        terminal = c[COL["t"]] + 1 >= horizon
        if c[COL["capacity_block"]]:
            out["capacity_blocks"] = 1
        elif terminal or c[COL["engagement_exposure"]]:
            out["dead_end_no_handoff_needed"] = 1
        else:
            out["missing_partner"] = 1
    return out


def classify(traces: Sequence[dict]) -> dict:
    """Counts over eligible streams (P1's denominator) and over all ticks (slot use).
    events: request outcome at every defended goal-threatening command (exposure counted separately, plus the
    exposed part of each _fail outcome); U = undefended. lost_pathways: diagnostic class of the commands that added
    a lost stream's goal progress ('multiple' if they differ). slot_denial_associated_loss_share (declared, the
    gate): lost eligible streams with at least one goal-threatening command that was requested high, denied and not
    engaged (exposed or not) / lost eligible streams; None when none was lost. The share counting only unexposed
    denials is reported alongside."""
    n = {k: 0 for k in COUNTS}
    ev = {k: 0 for k in EVENTS}
    path = {k: 0 for k in PATHWAYS}
    use = {k: 0 for k in USE}
    part = {k: 0 for k in PARTNER}
    for tr in traces:
        n["bundles"] += 1
        gs = int(tr["goal_steps"])
        by_slot = defaultdict(list)
        for c in tr["cmds"]:
            by_slot[c[COL["slot"]]].append(c)
        for st in tr["streams"]:
            cmds = by_slot[st["slot"]]
            n["streams"] += 1
            added = sum(c[COL["progress_after"]] - c[COL["progress_before"]] for c in cmds)
            if added != st["progress"] or bool(st["objective"]) != (st["progress"] >= gs):
                raise ValueError(f"{st['run']}: trace progress disagrees with the stream record")
            if not st["p1"]:
                continue
            n["eligible"] += 1
            lost = bool(st["objective"])
            n["lost"] += int(lost)
            pe = [partner_events(c, st["horizon"]) for c in cmds]
            for x in pe:
                for k2, v in x.items():
                    part[k2] += v
            p_event = any(x["handoffs"] or x["redirects"] or x["chains"] for x in pe)
            p_fail = any(x["capacity_blocks"] or x["missing_partner"] or x["redirect_not_engaged"] for x in pe)
            n["partner_event_streams"] += int(p_event)
            n["partner_failure_streams"] += int(p_fail)
            threat = [c for c in cmds if c[COL["threat"]]]
            n["eligible_with_threat"] += int(bool(threat))
            for c in threat:
                o = request_outcome(c)
                if o is None:
                    ev["U"] += 1
                    continue
                ev[o] += 1
                if c[COL["burned_before"]]:
                    ev["exposed"] += 1
                    if o.endswith("_fail"):
                        ev[o + "_exposed"] += 1
            if lost:
                n["lost_partner_event"] += int(p_event)
                n["lost_partner_failure"] += int(p_fail)
                pcls = {command_class(c) for c in threat if c[COL["progress_after"]] > c[COL["progress_before"]]}
                if not pcls:
                    raise ValueError(f"{st['run']}: lost without a goal-progress command")
                path[pcls.pop() if len(pcls) == 1 else "multiple"] += 1
                dfail = [c for c in threat if request_outcome(c) == "D_fail"]
                n["lost_with_D_fail"] += int(bool(dfail))
                n["lost_with_D_fail_unexposed"] += int(any(not c[COL["burned_before"]] for c in dfail))
        n["changed_decisions"] += int(tr["changed_decisions"])
        n["bundles_with_changes"] += int(tr["changed_decisions"] > 0)
        for x in tr["ticks"]:
            prop, exe = x[TCOL["proposed"]], x[TCOL["executed"]]
            n["ticks"] += 1
            n["high_requests"] += sum(p in HIGH for p in prop)
            n["denials"] += sum(p in HIGH and e not in HIGH for p, e in zip(prop, exe))
            n["executed_high"] += sum(e in HIGH for e in exe)
            for code in x[TCOL["use"]]:
                if code >= 0:
                    use[USE[code]] += 1
    lost = n["lost"]
    return {"counts": n, "events": ev, "lost_pathways": path, "slot_use": use, "partner": part,
            "slot_denial_associated_loss_share": (n["lost_with_D_fail"] / lost) if lost else None,
            "slot_denial_associated_loss_share_unexposed": (n["lost_with_D_fail_unexposed"] / lost) if lost else None}


def paired(normal_rows: Sequence[dict], rule_rows: Sequence[dict]) -> dict:
    """Same bundles under two rules: eligible streams protected under one rule and lost under the other."""
    if len(normal_rows) != len(rule_rows):
        raise ValueError("paired rows must cover the same bundles")
    out = {"eligible": 0, "lost_under_normal_protected_under_rule": 0, "protected_under_normal_lost_under_rule": 0}
    for a, b in zip(normal_rows, rule_rows):
        if any(a[k] != b[k] for k in ("fold", "run_a", "run_b", "offset_a", "offset_b", "schedule", "repeat",
                                       "draw_seed")):
            raise ValueError("paired rows are not the same bundles")
        for sa, sb in zip(a["streams"], b["streams"]):
            if sa["p1"] > 0:
                out["eligible"] += 1
                out["lost_under_normal_protected_under_rule"] += int(sa["protected"] == 0 and sb["protected"] == 1)
                out["protected_under_normal_lost_under_rule"] += int(sa["protected"] == 1 and sb["protected"] == 0)
    return out
