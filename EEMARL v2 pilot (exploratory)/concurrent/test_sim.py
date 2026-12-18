"""Tests for the concurrent simulator (2026-12-18). Run:  python test_sim.py   (any folder)."""
import itertools
import sys
from dataclasses import replace
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import numpy as np

import sim as S
import heuristics as H
from sim import E

sys.path.insert(0, str(S.V1))
import os
os.chdir(S.V1)
from eemarl import cells  # noqa: E402
from eemarl.envs.env import EEMARLEnv  # noqa: E402
from eemarl.envs.rules import PRIMARY  # noqa: E402

CFG, _ = cells.config()
FOLD = cells.fold_by_id("3_ssh_apt")
RUNS = cells.P.runs(FOLD, "val") + cells.P.runs(FOLD, "train")


def specs(run, n, seed):
    return cells.R.specs([run], seed, n, CFG)


def _spec(base, cmds_zone, engage, run_id, goal=None):
    """A hand-made spec: every command has the labels of base command 0; zones, engagement uniforms set."""
    n = len(cmds_zone)
    u = np.full((E.N_U, n), 0.999)
    u[E.U_ENGAGE] = [0.0 if e else 0.999 for e in engage]       # engaged iff rho > 0
    u[E.U_WIRE] = 0.0
    return replace(base, run_id=run_id, commands=(base.commands[0],) * n, u=u,
                   positions=np.array(cmds_zone, np.int64),
                   goal_cmd=np.array(goal if goal is not None else [False] * n, bool), p1=True)


def test_single_stream_equals_v1():
    """One stream, K=2, dead-end 0.4 (v.1 values): identical rewards, events and final statistics.
    One documented difference: v.1 records a wire for a lure on the LAST command (never used, the episode ends);
    0.2 records none, because no next command exists. Every other field must match."""
    rng = np.random.default_rng(0)
    crules = S.ConcurrentRules(k=CFG.k_capacity, dead_end_exposure=PRIMARY.dead_end_exposure, partner_capacity=1)
    cenv = S.ConcurrentEnv(CFG, crules)
    venv = EEMARLEnv(CFG, 64, PRIMARY)
    n_ep = 0
    n_terminal_wired = [0]
    for run in RUNS:
        for sp in specs(run, 6, 7):
            venv.reset(sp)
            cenv.reset([sp], [0])
            while not venv.done:
                a = rng.integers(0, 6, E.N_AGENTS)
                rv, dv, iv = venv.step(a)
                rc, dc, ic = cenv.step(a)
                sc = ic["streams"][0]
                assert abs(rv - rc) < 1e-12 and dv == dc, (rv, rc)
                assert iv["executed"] == ic["executed"] and iv["zone"] == sc["nz"]
                assert iv["engaged"] == sc["engaged"] and iv["exposed"] == sc["exposed"]
                terminal_lure = sc["engaged"] and sc["d"] in S.LURES and sc["t"] + 1 >= sp.horizon
                assert iv["wired"] == sc["wired"] or (terminal_lure and sc["wired"] == -1), (iv["wired"], sc)
                assert iv["chain"] == sc["chain"]
                n_terminal_wired[0] += int(terminal_lure and iv["wired"] >= 0)
            assert cenv.done
            v = venv.episode_stats()
            c = cenv.stream_stats()[0]
            for k in ("dwell", "depth", "protected", "exposed", "length", "lure_engagements", "lure_chains",
                      "dead_ends", "dead_end_exposures", "undefended_commands"):
                assert v[k] == c[k], (k, v[k], c[k])
            assert abs(v["cost"] - cenv.st["cost"]) < 1e-9 and v["denied_requests"] == cenv.st["denied_requests"]
            assert abs(v["episode_reward"] - cenv.st["reward"]) < 1e-9
            n_ep += 1
    assert n_ep >= 30
    print("   (v.1 parity: episodes", n_ep, "; terminal lures v.1 wired and 0.2 did not:", n_terminal_wired[0], ")")


def test_same_zone_one_response():
    base = specs(RUNS[0], 1, 1)[0]
    z = E.AGENT_ZONE[1]
    a1 = _spec(base, [z, z], [True, True], "a")
    a2 = _spec(base, [z, z], [True, True], "b")
    env = S.ConcurrentEnv(CFG, S.ConcurrentRules(k=1))
    env.reset([a1, a2], [0, 0])
    act = np.zeros(E.N_AGENTS, np.int64)
    act[1] = 1
    _, _, info = env.step(act)
    assert [r["d"] for r in info["streams"]] == [1, 1]          # one response, applied to both commands
    assert env.st["same_zone_ticks"] == 1


def test_budget_rotating_priority():
    base = specs(RUNS[0], 1, 1)[0]
    env = S.ConcurrentEnv(CFG, S.ConcurrentRules(k=1))
    env.reset([_spec(base, [E.AGENT_ZONE[0]] * 8, [False] * 8, "a")], [0])
    for t in range(4):
        out = env.arbitrate(np.array([2, 5, 2, 5]))
        assert [int(x) in S.HIGH for x in out].count(True) == 1 and int(out[t % 4]) in S.HIGH   # (t + j) % 4
        env.step(np.array([2, 5, 2, 5]))
    assert env.st["denied_requests"] == 12 and env.st["budget_binding_ticks"] == 4


def _lure_world(cap, k=2):
    """Two streams lure in zones of agents 0 and 1 at tick 0; agent 2 is the only high zone."""
    base = specs(RUNS[0], 1, 1)[0]
    lure = next(a for a in (3, 4) if S.ConcurrentEnv(CFG).score(base.commands[0], a) > 0)
    high = next(a for a in (2, 5) if S.ConcurrentEnv(CFG).score(base.commands[0], a) > 0)
    za, zb, zp = E.AGENT_ZONE[0], E.AGENT_ZONE[1], E.AGENT_ZONE[2]
    sa = _spec(base, [za, za], [True, True], "a")
    sb = _spec(base, [zb, zb], [True, True], "b")
    env = S.ConcurrentEnv(CFG, S.ConcurrentRules(k=k, partner_capacity=cap))
    env.reset([sa, sb], [0, 0])
    act = np.array([lure, lure, high, 0])
    return env, act, zp, high


def test_partner_capacity_and_handoff_counts():
    env, act, zp, high = _lure_world(cap=1)
    _, _, info = env.step(act)
    wired = [r["wired"] for r in info["streams"]]
    assert sorted(wired) == [-1, zp]                              # one handoff, one blocked
    st = {s.key: s.st for s in env.streams}
    assert sum(x["handoffs_reserved"] for x in st.values()) == 1
    assert sum(x["capacity_blocks"] for x in st.values()) == 1 and sum(x["dead_ends"] for x in st.values()) == 1
    # next tick: the redirected command is engaged in the partner zone with a high response -> chain
    _, _, info = env.step(np.array([0, 0, high, 0]))
    moved = [r for r in info["streams"] if r["followed"]]
    assert len(moved) == 1 and moved[0]["nz"] == zp and moved[0]["engaged"] and moved[0]["chain"]
    st = {s.key: s.st for s in env.streams}
    assert sum(x["redirects"] for x in st.values()) == 1 and sum(x["redirects_engaged"] for x in st.values()) == 1
    assert sum(x["lure_chains"] for x in st.values()) == 1
    env, act, zp, _ = _lure_world(cap=2)                         # capacity 2: both handed off
    _, _, info = env.step(act)
    assert [r["wired"] for r in info["streams"]] == [zp, zp]


def _two_lures(len_a, len_b, exposed_a=False, cap=1, same_zone=False, swap=False):
    """Stream a and b lure at tick 0 in zones of agents 0 and 1; agent 2 is the only high zone (one partner).
    Stream a has priority at tick 0 (zone of agent 0 first), so it would take the partner if it reserved one."""
    base = specs(RUNS[0], 1, 1)[0]
    e0 = S.ConcurrentEnv(CFG)
    lure = next(a for a in (3, 4) if e0.score(base.commands[0], a) > 0)
    high = next(a for a in (2, 5) if e0.score(base.commands[0], a) > 0)
    za, zb, zp = E.AGENT_ZONE[0], E.AGENT_ZONE[1], E.AGENT_ZONE[2]
    sa = _spec(base, [za] * len_a, [True] * len_a, "a")
    sb = _spec(base, [za if same_zone else zb] * len_b, [True] * len_b, "b")
    if exposed_a:
        sa.u[E.U_BURN, 0] = 0.0                                   # the lure's own command exposes stream a
    env = S.ConcurrentEnv(CFG, S.ConcurrentRules(k=2, partner_capacity=cap))
    env.reset([sb, sa] if swap else [sa, sb], [0, 0])
    _, _, info = env.step(np.array([lure, lure, high, 0]))
    return env, {r["s"]: r for r in info["streams"]}, zp


def test_terminal_lure_reserves_nothing():
    env, r, zp = _two_lures(1, 3)                                 # a's lure is on its last command
    a, b = (next(s for s in env.streams if s.key == k) for k in "ab")
    assert r["a"]["wired"] == -1 and a.pending == -1 and a.done
    assert a.st["terminal_lures"] == 1 and a.st["handoffs_reserved"] == 0 and a.st["dead_ends"] == 0
    assert r["b"]["wired"] == zp and b.st["handoffs_reserved"] == 1 and b.st["capacity_blocks"] == 0
    for same, swap in ((True, False), (False, True), (True, True)):   # same zone, input order swapped
        env, r, zp = _two_lures(1, 3, same_zone=same, swap=swap)
        assert r["a"]["wired"] == -1 and r["b"]["wired"] == zp, (same, swap, r)
    env, r, zp = _two_lures(3, 3)                                 # control: both nonterminal -> a takes it
    assert r["a"]["wired"] == zp and r["b"]["wired"] == -1
    assert next(s for s in env.streams if s.key == "b").st["capacity_blocks"] == 1


def test_exposed_lure_reserves_nothing():
    env, r, zp = _two_lures(3, 3, exposed_a=True)
    a, b = (next(s for s in env.streams if s.key == k) for k in "ab")
    assert r["a"]["exposed"] and r["a"]["wired"] == -1 and a.pending == -1 and a.burned
    assert a.st["exposed_lures"] == 1 and a.st["handoffs_reserved"] == 0 and a.st["capacity_blocks"] == 0
    assert r["b"]["wired"] == zp and b.st["handoffs_reserved"] == 1


def test_terminal_lure_without_partner_is_dead_end_as_v1():
    base = specs(RUNS[0], 1, 1)[0]
    e0 = S.ConcurrentEnv(CFG)
    lure = next(a for a in (3, 4) if e0.score(base.commands[0], a) > 0)
    sa = _spec(base, [E.AGENT_ZONE[0]], [True], "a")
    sa.u[E.U_DEAD, 0] = 0.0
    env = S.ConcurrentEnv(CFG, S.ConcurrentRules(k=2, dead_end_exposure=1.0))
    env.reset([sa], [0])
    env.step(np.array([lure, 0, 0, 0]))
    st = env.streams[0].st
    assert st["terminal_lures"] == 1 and st["dead_ends"] == 1 and st["dead_end_exposures"] == 1


def test_rules_and_reset_validation():
    for bad in (dict(k=-1), dict(k=5), dict(k=1.5), dict(partner_capacity=0), dict(dead_end_exposure=1.5)):
        try:
            S.ConcurrentRules(**bad)
            raise AssertionError(f"accepted {bad}")
        except ValueError:
            pass
    env = S.ConcurrentEnv(CFG)
    sa, sb = specs(RUNS[0], 1, 3)[0], specs(RUNS[1], 1, 4)[0]
    for specs_, offs in (([sa, sb], [1, 2]), ([sa, sb], [0, -1]), ([sa, sa], [0, 0]), ([sa, sb], [0, 1.0]),
                         ([sa], [0, 0])):
        try:
            env.reset(specs_, offs)
            raise AssertionError(f"accepted offsets {offs}")
        except ValueError:
            pass


def test_dead_end_exposure_setting():
    for p, expect in ((0.0, False), (1.0, True)):
        env, act, _, _ = _lure_world(cap=1)
        env.crules = S.ConcurrentRules(k=2, dead_end_exposure=p)
        env.rules = replace(env.rules, dead_end_exposure=p)
        for s in env.streams:
            s.spec.u[E.U_DEAD] = 0.5
        _, _, info = env.step(act)
        assert any(r["exposed"] for r in info["streams"]) == expect


def test_protection_rule():
    base = specs(RUNS[0], 1, 1)[0]
    zt = base.target
    s_goal = _spec(base, [zt, zt, zt], [False, False, False], "g", goal=[False, True, False])
    s_safe = _spec(base, [zt, zt, zt], [False, True, False], "h", goal=[False, True, False])
    env = S.ConcurrentEnv(CFG)
    st, rows = S.run_episode(env, [s_goal, s_safe], [0, 1], lambda v: np.zeros(E.N_AGENTS, np.int64))
    by = {r["run"]: r for r in rows}
    assert by["g"]["protected"] == 0.0 and by["g"]["completed"] == 1.0 and by["g"]["length"] == 2
    assert by["h"]["completed"] == 1.0
    env.reset([s_goal, s_safe], [0, 1])
    env.step(np.zeros(E.N_AGENTS, np.int64))
    try:
        env.stream_stats()
        raise AssertionError("an unfinished episode was scored")
    except RuntimeError:
        pass


def test_order_invariance_and_view_is_past_only():
    a, b = RUNS[0], RUNS[1]
    sa, sb = specs(a, 1, 3)[0], specs(b, 1, 4)[0]
    for c in H.factorial():
        env = S.ConcurrentEnv(CFG)
        st1, r1 = S.run_episode(env, [sa, sb], [0, 2], H.Joint(env, *c))
        env2 = S.ConcurrentEnv(CFG)
        st2, r2 = S.run_episode(env2, [sb, sa], [2, 0], H.Joint(env2, *c))
        assert st1 == st2 and sorted(map(str, r1)) == sorted(map(str, r2)), c
    env = S.ConcurrentEnv(CFG)
    env.reset([sa, sb], [0, 1])
    while not env.done:
        v = env.view()
        for ag in v["agents"]:
            for key, lab in ag["seen"] + ag["wired"]:
                s = next(x for x in env.streams if x.key == key)
                assert lab == (s.spec.commands[s.t - 1] if s.t > 0 else None)   # only the command executed last
        env.step(np.random.default_rng(env.T).integers(0, 6, E.N_AGENTS))


class _OnlyScore:
    """Gives an allowed heuristic nothing but the response scores; any other access to the world fails."""
    def __init__(self, env):
        self._env = env

    def score(self, labels, a):
        return self._env.score(labels, a)


def test_allowed_heuristics_use_only_the_view():
    env = S.ConcurrentEnv(CFG, S.ConcurrentRules(k=1))
    for c in [c for c in H.factorial() if c[0] == "allowed"]:
        pol = H.Joint(_OnlyScore(env), *c)
        env.reset([specs(RUNS[0], 1, 8)[0], specs(RUNS[1], 1, 9)[0]], [0, 2])
        while not env.done:
            env.step(pol(env.view()))
    for info in ("current", "current_goal"):
        env.reset([specs(RUNS[0], 1, 8)[0]], [0])
        try:
            H.Independent(_OnlyScore(env), info)(env.view())
            raise AssertionError("the privileged reference should need the world state")
        except AttributeError:
            pass


def test_every_rule_respects_budget():
    """Every rule applies the K budget itself, so the simulator never has to deny a request."""
    for k in (1, 2):
        env = S.ConcurrentEnv(CFG, S.ConcurrentRules(k=k))
        for c in H.factorial():
            pol = H.Joint(env, *c)
            for run_a, run_b in itertools.combinations(RUNS[:3], 2):
                env.reset([specs(run_a, 1, 5)[0], specs(run_b, 1, 6)[0]], [0, 2])
                while not env.done:
                    a = pol(env.view())
                    assert sum(int(x) in S.HIGH for x in a) <= k
                    env.step(a)
                assert env.st["denied_requests"] == 0, c


def test_independent_equals_simulator_budget():
    """rotating/ordinary/none = each agent proposes its own want and the SIMULATOR's budget rule decides."""
    for k in (1, 2):
        env = S.ConcurrentEnv(CFG, S.ConcurrentRules(k=k))
        for info in H.INFO:
            pol = H.Independent(env, info)
            for run_a, run_b in itertools.combinations(RUNS[:4], 2):
                for off in ((0, 0), (0, 3)):
                    env.reset([specs(run_a, 1, 7)[0], specs(run_b, 1, 8)[0]], list(off))
                    while not env.done:
                        v = env.view()
                        raw = np.zeros(E.N_AGENTS, np.int64)
                        for i, w in H.agent_wants(env, v, info).items():
                            raw[i] = w["hi"] if w["high"] else w["cheap"]
                        a = pol(v)
                        assert (env.arbitrate(raw) == a).all(), (info, k)
                        env.step(a)


class _Fixed(H.Joint):
    def __init__(self, W, **kw):
        super().__init__(None, **kw)
        self.W = W

    def wants(self, view):
        return self.W


def _w(high, hi, cheap, margin, threat=False):
    return {"high": high, "hi": hi, "cheap": cheap, "margin": margin, "lure": cheap in S.LURES, "threat": threat}


def test_each_switch_changes_only_its_part():
    view = {"tick": 0, "k": 1, "partner_capacity": 1, "agents": []}
    W = {0: _w(True, 2, 1, 0.1), 1: _w(True, 5, 3, 0.5)}
    assert list(_Fixed(W)(view)) == [2, 0, 0, 0]                                     # rotating: agent 0 first
    assert list(_Fixed(W, slot="priority")(view)) == [0, 5, 0, 0]                    # priority: larger margin
    assert list(_Fixed(W, denied="cheap")(view)) == [2, 3, 0, 0]                     # denied -> cheap (a lure)
    assert list(_Fixed(W, slot="priority", denied="cheap")(view)) == [1, 5, 0, 0]
    p = _Fixed(W, denied="cheap", partner="provide")                                 # lure served by granted zone
    assert list(p(view)) == [2, 3, 0, 0] and p.last["partners_added"] == 0 and p.last["lures_without_partner"] == 0
    assert p.last["high_wants"] == 2 and p.last["high_wants_unserved"] == 1
    W1 = {0: _w(True, 2, 1, 0.9), 1: _w(False, 5, 3, -0.1), 2: _w(False, 2, 4, -0.1)}
    p = _Fixed(W1, partner="provide")                     # capacity 1: second lure unserved, no slot to add one
    assert list(p(view)) == [2, 3, 4, 0] and p.last["partners_added"] == 0 and p.last["lures_without_partner"] == 1
    W2 = {2: _w(False, 5, 4, -0.2)}                                                  # one lure, no high want
    p = _Fixed(W2)
    assert list(p(view)) == [0, 0, 4, 0] and p.last["lures_without_partner"] == 1
    p = _Fixed(W2, partner="provide")
    assert list(p(view)) == [5, 0, 4, 0] and p.last["partners_added"] == 1           # idle agent 0 partners
    view2 = dict(view, tick=1)
    assert list(_Fixed(W2, partner="provide")(view2)) == [0, 5, 4, 0]                # rotation moves to agent 1
    W3 = {0: _w(True, 2, 1, 0.9), 3: _w(True, 5, 1, 0.1, threat=True)}
    assert list(_Fixed(W3, slot="priority")(view)) == [0, 0, 0, 5]                   # goal command first
    assert list(_Fixed(W3)(view)) == [2, 0, 0, 0]                                     # rotating ignores it
    assert len(H.factorial()) == 24 and len({H.Joint(None, *c).name for c in H.factorial()}) == 24
    for bad in (("x",), ("allowed", "x"), ("allowed", "rotating", "x"), ("allowed", "rotating", "cheap", "x")):
        try:
            H.Joint(None, *bad)
            raise AssertionError(bad)
        except ValueError:
            pass


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_") and callable(fn):
            fn()
            print("PASS", name, flush=True)
