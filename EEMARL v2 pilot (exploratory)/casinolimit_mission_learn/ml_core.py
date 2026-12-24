"""Learned zone policies for CasinoLimit mission v1.1 (development study, 2026-12-24).

Four zone agents, each with its OWN actor (no parameter sharing). Each actor sees only its zone's local,
past observation (mission.Mission.observe) turned into a fixed vector by `local_features`.

  critic   local    IPPO: value_i(local features of i)
           central  MAPPO: value_i(all four local features + privileged stream state), training only
  credit   gae      team reward, GAE(lambda), the same advantage for all four agents
           cf       counterfactual credit of agent i at tick t (as multifront/mf_rollout.py):
                        C = [r + gamma V_i(s')] - [r_cf + gamma V_i(s'_cf)]
                    the second branch replays the same tick from a copy of the environment, with the same
                    pre-keyed draws, in which i answers null_response and sends nothing; the other agents keep
                    their actions (messages arrive one tick later, so nobody reacts within the tick).
                    C = 0 exactly when i already answered null and stayed silent.
  messages comm     a second head: none, or a preparation request to zone (i + 1..3) mod 4
           silent   no message head; nothing is ever sent

The mission environment is pinned by hash; nothing here changes its rules.
"""
from __future__ import annotations

import hashlib
import json
import math
import random
import sys
import time
from pathlib import Path

import numpy as np
import torch
import torch.nn as nn

HERE = Path(__file__).resolve().parent
MISSION_DIR = HERE.parent / 'casinolimit_mission_v1_1'
PINNED = {'mission.py': '39bc1b08945d7db7b6274abd88ee5802414fe22d0b1214a41fcfcf9455776fda',
          'run_audit.py': 'f06aa02db39fb84a2554c92816ac1de7731d6d09d9674588e757d6b22fa38851',
          'payoff_cl.json': '137a7bd0edb944511dea4cb578e425e934686d37319bb15640ed269ce0c05e6b'}


def sha_lf(path):
    return hashlib.sha256(Path(path).read_bytes().replace(b'\r\n', b'\n')).hexdigest()


for _f, _h in PINNED.items():
    if sha_lf(MISSION_DIR / _f) != _h:
        raise RuntimeError(f'{_f} is not the pinned mission v1.1 file')
sys.path.insert(0, str(MISSION_DIR))
import mission as MS  # noqa: E402
import run_audit as RA  # noqa: E402

A, NR, NM, NS = 4, 6, 4, 3                      # agents, responses, message options, streams per bundle
TACTICS = sorted(set(MS.TACTIC.values()))
TI = {t: i for i, t in enumerate(TACTICS)}
NT = len(TACTICS)
LOCAL_DIM = 4 + 3 + 3 * NT + 1 + 1 + 4 + 1 + NR + 1 + 4      # last 4: public clock tick mod 4
STREAM_DIM = 10
CENTRAL_DIM = A * LOCAL_DIM + NS * STREAM_DIM + A
LOCAL_CRITIC_DIM = LOCAL_DIM + A
FOLDS = RA.FOLDS

ARMS = {
    'IPPO_silent':     dict(critic='local', credit='gae', comm=False),
    'IPPO_comm':       dict(critic='local', credit='gae', comm=True),
    'MAPPO_comm':      dict(critic='central', credit='gae', comm=True),
    'IPPO_CF_comm':    dict(critic='local', credit='cf', comm=True),
    'MAPPO_CF_comm':   dict(critic='central', credit='cf', comm=True),
    'MAPPO_CF_silent': dict(critic='central', credit='cf', comm=False),
}
SEEDS = (10, 11, 12, 13, 14)
# Declared before any training run; not tuned.
HP = dict(updates=200, ticks=128, envs=16, hidden=128, lr=1e-4, gamma=0.99, gae_lambda=0.95, clip=0.2,
          epochs=4, minibatches=4, entropy_start=0.0, entropy_end=0.0, value_coef=0.5, max_grad_norm=0.5,
          eval_every=10, init='bc', teacher='coordinated_messages', bc_episodes=400, bc_epochs=30, bc_lr=1e-3,
          value_warmup=10, bc_coef=0.0, cf_horizon=8)
# Development history of these values (CL1/CL3 validation, 100-update tests, 2026-12-24/25): from scratch no arm
# learns containment; entropy 0.01 and lr 3e-4 break the cloned protocol; one-tick CF collapses to P1 0;
# an 8-tick CF keeps MAPPO_CF near the clone. See README.md.
REWARD = dict(engaged=1.0, new_technique=1.0, exposure=-5.0, breach=-10.0, harden=0.0, cost=1.0)
SCORE = 'P1 + 0.01 * E1 on the fold\'s validation bundles (greedy actions)'


# ── features ───────────────────────────────────────────────────────────────────────────────────────────
def _tactics(labels, out, offset):
    for t in labels:
        out[offset + TI[MS.TACTIC[t]]] = 1.0


def local_features(o, tick):
    """The local observation of one zone as a vector: nothing else enters an actor."""
    v = np.zeros(LOCAL_DIM, np.float32)
    v[o['zone']] = 1.0
    p = 4
    ses = o['sessions']
    v[p] = sum(not x['decoy'] for x in ses) / NS
    v[p + 1] = sum(x['decoy'] for x in ses) / NS
    v[p + 2] = sum(x['contained'] for x in ses) / NS
    p += 3
    for labels, dec in o['recent']:
        _tactics(labels, v, p + (NT if dec else 0))
    p += 2 * NT
    hist = o['history']
    if hist:
        cnt = np.zeros(NT, np.float32)
        for labels in hist:
            for tac in {MS.TACTIC[t] for t in labels}:
                cnt[TI[tac]] += 1.0
        v[p:p + NT] = cnt / 16.0
    p += NT
    v[p] = float(MS._alert(o))
    v[p + 1] = len(o['inbox']) / 3.0
    p += 2
    for z in o['inbox']:
        v[p + z] = 1.0
    p += 4
    v[p] = float(o['sent_last'])
    v[p + 1 + o['last_executed']] = 1.0
    p += 1 + NR
    v[p] = min(tick, 512) / 512.0
    v[p + 1 + tick % 4] = 1.0
    return v


def stream_state(env):
    """Privileged per-stream state for the central critic only (training time)."""
    out = np.zeros(NS * STREAM_DIM, np.float32)
    for i, s in enumerate(env.streams):
        g, tm = env.targets[i]
        L = len(env.runs[i]['commands'])
        nxt = env.runs[i]['commands'][s['index']]['machine'] if s['index'] < L else None
        out[i * STREAM_DIM:(i + 1) * STREAM_DIM] = [
            float(s['active']), float(s['decoy'] is not None), float(s['mode'] == 'contained'), float(s['burned']),
            float(s['hardened']), min(s['decoy_time'], 10) / 10.0, s['index'] / L, float(tm is not None),
            float(g is not None and s['index'] < g), float(tm is not None and nxt == tm)]
    return out


def critic_inputs(env, feats, central):
    """(A, dim) critic rows of one environment."""
    eye = np.eye(A, dtype=np.float32)
    if central:
        shared = np.concatenate([feats.reshape(-1), stream_state(env)])
        return np.concatenate([np.repeat(shared[None], A, 0), eye], 1)
    return np.concatenate([feats, eye], 1)


# ── a cheap copy of the environment for counterfactual branches ───────────────────────────────────────
def clone(env):
    c = MS.Mission.__new__(MS.Mission)
    c.cfg, c.seed, c.tick, c.runs, c.targets = env.cfg, env.seed, env.tick, env.runs, env.targets
    c.streams = [dict(s, depth=set(s['depth'])) for s in env.streams]
    c.inbox, c.recent = list(env.inbox), list(env.recent)
    c.history = [h[-16:] for h in env.history]
    c.last, c.sent_last, c.cost = list(env.last), list(env.sent_last), env.cost
    c.counts, c.events = dict(env.counts), []
    return c


def step_env(env, actions, w=REWARD):
    """Step and return (team reward with weights w, done). New techniques and hardenings come from stream state."""
    before = sum(len(s['depth']) for s in env.streams)
    hard = sum(s['hardened'] for s in env.streams)
    _, _, done, info = env.step(actions)
    new = sum(len(s['depth']) for s in env.streams) - before
    r = w['new_technique'] * new - w['cost'] * info['cost'] + w['harden'] * (sum(s['hardened'] for s in env.streams) - hard)
    for row in info['rows']:
        r += w['engaged'] * row['engaged'] + w['exposure'] * row['exposed'] + w['breach'] * row['breach']
    return r, done


# ── networks ───────────────────────────────────────────────────────────────────────────────────────────
def mlp(d, h, out):
    return nn.Sequential(nn.Linear(d, h), nn.Tanh(), nn.Linear(h, h), nn.Tanh(), nn.Linear(h, out))


class Actor(nn.Module):
    def __init__(self, hidden, comm):
        super().__init__()
        self.comm = comm
        self.body = nn.Sequential(nn.Linear(LOCAL_DIM, hidden), nn.Tanh(), nn.Linear(hidden, hidden), nn.Tanh())
        self.resp = nn.Linear(hidden, NR)
        self.msg = nn.Linear(hidden, NM) if comm else None

    def forward(self, x):
        h = self.body(x)
        return self.resp(h), (self.msg(h) if self.comm else None)


class Team(nn.Module):
    """Four actors and four critics, no parameter sharing."""
    def __init__(self, arm, hidden):
        super().__init__()
        self.arm = ARMS[arm]
        self.actors = nn.ModuleList(Actor(hidden, self.arm['comm']) for _ in range(A))
        cd = CENTRAL_DIM if self.arm['critic'] == 'central' else LOCAL_CRITIC_DIM
        self.critics = nn.ModuleList(mlp(cd, hidden, 1) for _ in range(A))

    def logits(self, feats):                                  # feats (N, A, D)
        out = [self.actors[i](feats[:, i]) for i in range(A)]
        resp = torch.stack([o[0] for o in out], 1)
        msg = torch.stack([o[1] for o in out], 1) if self.arm['comm'] else None
        return resp, msg

    def values(self, crit):                                   # crit (N, A, C)
        return torch.stack([self.critics[i](crit[:, i]).squeeze(-1) for i in range(A)], 1)


def icdf(logits, u):
    """Inverse-CDF draw: the same uniform gives the same action for the same distribution."""
    c = torch.softmax(logits, -1).cumsum(-1)
    return (c < u.unsqueeze(-1)).sum(-1).clamp(max=logits.shape[-1] - 1)


def to_actions(resp, msg):
    """numpy (A,) responses and message choices -> mission Actions."""
    out = []
    for z in range(A):
        k = 0 if msg is None else int(msg[z])
        out.append(MS.Action(int(resp[z]), () if k == 0 else (((z + k) % A),)))
    return out


# ── bundles ────────────────────────────────────────────────────────────────────────────────────────────
_CORPUS = None


def corpus():
    global _CORPUS
    if _CORPUS is None:
        _CORPUS = RA.corpus()
    return _CORPUS


def fold_runs(fold, split):
    runs, folds = corpus()
    f = folds[FOLDS.index(fold)]
    return sorted(r for r in f[split + '_runs'] if len(runs[r]['commands']) >= 8)


def eval_bundles(fold, split, bundles=12, repeats=3):
    """Validation: exactly the rule audit's bundles. Test: the same construction on the fold's test attackers."""
    runs, _ = corpus()
    fi = FOLDS.index(fold)
    ids = fold_runs(fold, split)
    rng = random.Random((479010 if split == 'val' else 579010) + fi)
    jobs = []
    for b in range(bundles):
        picked = rng.sample(ids, 3)
        for rep in range(repeats):
            jobs.append(dict(fold=fold, bundle=b, repeat=rep, runs=picked,
                             seed=(0 if split == 'val' else 500000) + fi * 1000000 + b * 100 + rep))
    if split == 'val':
        assert jobs == [j for j in RA.plan(bundles, repeats)[1] if j['fold'] == fold]
    return [([runs[r] for r in j['runs']], j['seed']) for j in jobs]


# ── evaluation ─────────────────────────────────────────────────────────────────────────────────────────
@torch.no_grad()
def evaluate(team, bundles, config=MS.Config()):
    """Greedy actions; returns RA.aggregate-style metrics pooled over the bundles."""
    rows = []
    for runs, seed in bundles:
        env = MS.Mission(runs, seed, config)
        while not env.done:
            obs = env.observe()
            f = torch.as_tensor(np.stack([local_features(o, env.tick) for o in obs]))[None]
            resp, msg = team.logits(f)
            r = resp[0].argmax(-1).numpy()
            m = msg[0].argmax(-1).numpy() if msg is not None else None
            env.step(to_actions(r, m))
        rows.append(dict(metrics=env.summary()))
    return RA.aggregate(rows)


def score(m):
    return (m['P1'] or 0.0) + 0.01 * m['E1']


# ── training ───────────────────────────────────────────────────────────────────────────────────────────
class Trainer:
    def __init__(self, arm, fold, seed, hp=None, log=print, reward=None):
        self.arm, self.fold, self.seed = arm, fold, seed
        self.hp = dict(HP, **(hp or {}))
        self.w = dict(REWARD, **(reward or {}))
        self.cfg = ARMS[arm]
        self.central = self.cfg['critic'] == 'central'
        self.log = log
        torch.manual_seed(seed)
        np.random.seed(seed)
        self.rng = random.Random(seed * 7919 + FOLDS.index(fold))
        self.gen = torch.Generator().manual_seed(seed)
        self.team = Team(arm, self.hp['hidden'])
        self.opt = torch.optim.Adam(self.team.parameters(), lr=self.hp['lr'])
        self.train_ids = fold_runs(fold, 'train')
        self.runs = corpus()[0]
        self.envs = [self.new_env() for _ in range(self.hp['envs'])]
        self.returns = [0.0] * self.hp['envs']
        self.episodes = []

    def new_env(self):
        picked = self.rng.sample(self.train_ids, NS)
        return MS.Mission([self.runs[r] for r in picked], self.rng.randrange(2 ** 31))

    def _feats(self, env):
        return np.stack([local_features(o, env.tick) for o in env.observe()])

    def rollout(self):
        """One PPO batch. Actions are drawn by inverse CDF from per-(tick, bundle, agent) uniforms, so a
        counterfactual branch that is in the same state as the real bundle draws the same actions."""
        hp = self.hp
        T, NE, H, cf = hp['ticks'], hp['envs'], hp['cf_horizon'], self.cfg['credit'] == 'cf'
        gam = hp['gamma']
        F = np.zeros((T, NE, A, LOCAL_DIM), np.float32)
        C = np.zeros((T + 1, NE, A, CENTRAL_DIM if self.central else LOCAL_CRITIC_DIM), np.float32)
        R, D = np.zeros((T, NE), np.float32), np.zeros((T, NE), np.float32)
        ACT, MSG = np.zeros((T, NE, A), np.int64), np.zeros((T, NE, A), np.int64)
        LOGP, LOGPM = np.zeros((T, NE, A), np.float32), np.zeros((T, NE, A), np.float32)
        branches, pending = [], []        # finished: (t0, e, i, n steps, discounted cf return, cf critic row | None)

        def finish(br, alive):
            row = critic_inputs(br['env'], self._feats(br['env']), self.central)[br['i']] if alive else None
            branches.append((br['t0'], br['e'], br['i'], br['n'], br['ret'], row))

        self.team.eval()
        with torch.no_grad():
            for t in range(T):
                for e, env in enumerate(self.envs):
                    F[t, e] = self._feats(env)
                    C[t, e] = critic_inputs(env, F[t, e], self.central)
                U = torch.rand(NE, A, 2, generator=self.gen)
                resp, msg = self.team.logits(torch.as_tensor(F[t]))
                a = icdf(resp, U[..., 0])
                LOGP[t] = torch.log_softmax(resp, -1).gather(-1, a.unsqueeze(-1)).squeeze(-1).numpy()
                ACT[t] = a.numpy()
                if msg is not None:
                    m = icdf(msg, U[..., 1])
                    LOGPM[t] = torch.log_softmax(msg, -1).gather(-1, m.unsqueeze(-1)).squeeze(-1).numpy()
                    MSG[t] = m.numpy()
                # branches already running: same uniforms as their real bundle this tick, everybody follows the policy
                if pending:
                    Fb = torch.as_tensor(np.stack([self._feats(br['env']) for br in pending]))
                    rb, mb = self.team.logits(Fb)
                    Ub = U[[br['e'] for br in pending]]
                    ab = icdf(rb, Ub[..., 0]).numpy()
                    mbn = icdf(mb, Ub[..., 1]).numpy() if mb is not None else None
                    still = []
                    for k, br in enumerate(pending):
                        r_cf, d_cf = step_env(br['env'], to_actions(ab[k], None if mbn is None else mbn[k]), self.w)
                        br['ret'] += gam ** br['n'] * r_cf
                        br['n'] += 1
                        if d_cf or br['n'] >= H:
                            finish(br, not d_cf)
                        else:
                            still.append(br)
                    pending = still
                for e, env in enumerate(self.envs):
                    acts = to_actions(ACT[t, e], MSG[t, e] if msg is not None else None)
                    if cf:
                        for i in range(A):
                            if acts[i].response == 0 and not acts[i].send:
                                continue                  # credit exactly 0
                            alt = clone(env)
                            alt_acts = list(acts)
                            alt_acts[i] = MS.Action(0)
                            r_cf, d_cf = step_env(alt, alt_acts, self.w)
                            br = dict(t0=t, e=e, i=i, n=1, ret=r_cf, env=alt)
                            if d_cf or H == 1:
                                finish(br, not d_cf)
                            else:
                                pending.append(br)
                    r, done = step_env(env, acts, self.w)
                    R[t, e], D[t, e] = r, float(done)
                    self.returns[e] += r
                    if done:                              # the real attack ended: stop this bundle's branches
                        for br in [x for x in pending if x['e'] == e]:
                            finish(br, not br['env'].done)
                        pending = [x for x in pending if x['e'] != e]
                        self.episodes.append(dict(env.summary(), train_return=self.returns[e]))
                        self.envs[e] = self.new_env()
                        self.returns[e] = 0.0
            for br in pending:                            # end of the batch: bootstrap both branches
                finish(br, not br['env'].done)
            for e, env in enumerate(self.envs):
                C[T, e] = critic_inputs(env, self._feats(env), self.central)
        return dict(F=F, C=C, R=R, D=D, ACT=ACT, MSG=MSG, LOGP=LOGP, LOGPM=LOGPM, branches=branches)

    def advantages(self, b):
        hp = self.hp
        T, NE = b['R'].shape
        with torch.no_grad():
            v = self.team.values(torch.as_tensor(b['C'].reshape((T + 1) * NE, A, -1))).reshape(T + 1, NE, A).numpy()
        gam, lam = hp['gamma'], hp['gae_lambda']
        adv = np.zeros((T, NE, A), np.float32)
        last = np.zeros((NE, A), np.float32)
        for t in reversed(range(T)):
            live = (1.0 - b['D'][t])[:, None]
            delta = b['R'][t][:, None] + gam * v[t + 1] * live - v[t]
            last = delta + gam * lam * live * last
            adv[t] = last
        ret = adv + v[:T]
        info = {}
        if self.cfg['credit'] != 'cf':
            return (adv, adv), ret, info
        # counterfactual credit over n ticks (n = cf_horizon unless the attack or the batch ended first):
        #   C = [sum_k gamma^k r_{t+k} + gamma^n V_i(s_{t+n})] - [same along the branch where i answered null at t]
        br = b['branches']
        vcf = np.zeros(len(br), np.float32)               # a finished branch has value 0
        with torch.no_grad():
            for i in range(A):
                k = [n for n, x in enumerate(br) if x[2] == i and x[5] is not None]
                if k:
                    vcf[k] = self.team.critics[i](torch.as_tensor(np.stack([br[n][5] for n in k]))).squeeze(-1).numpy()
        c = np.zeros((T, NE, A), np.float32)
        for q, (t0, e, i, n, cf_ret, _) in enumerate(br):
            real, alive = 0.0, 1.0
            for k in range(n):
                real += gam ** k * b['R'][t0 + k, e]
                if b['D'][t0 + k, e]:
                    alive = 0.0
                    break
            real += gam ** n * v[t0 + n, e, i] * alive
            c[t0, e, i] = real - (cf_ret + gam ** n * vcf[q])
        info = dict(branches=len(br), mean_abs_credit=float(np.abs(c).mean()))
        # one-tick credit cannot see a message's effect (it acts a tick later): the message head then keeps GAE
        return (c, c if hp['cf_horizon'] > 1 else adv), ret, info

    def update(self, b, u):
        hp = self.hp
        (adv, adv_m), ret, info = self.advantages(b)
        T, NE = b['R'].shape
        N = T * NE
        OLDM = torch.as_tensor(b['LOGPM'].reshape(N, A))
        ADVM = torch.as_tensor(adv_m.reshape(N, A))
        ADVM = (ADVM - ADVM.mean()) / (ADVM.std() + 1e-8)
        F = torch.as_tensor(b['F'].reshape(N, A, -1))
        C = torch.as_tensor(b['C'][:T].reshape(N, A, -1))
        ACT = torch.as_tensor(b['ACT'].reshape(N, A))
        MSG = torch.as_tensor(b['MSG'].reshape(N, A))
        OLD = torch.as_tensor(b['LOGP'].reshape(N, A))
        ADV = torch.as_tensor(adv.reshape(N, A))
        ADV = (ADV - ADV.mean()) / (ADV.std() + 1e-8)
        RET = torch.as_tensor(ret.reshape(N, A))
        frac = u / max(1, hp['updates'] - 1)
        ent_coef = hp['entropy_start'] + (hp['entropy_end'] - hp['entropy_start']) * frac
        self.team.train()
        g = torch.Generator().manual_seed(self.seed * 100003 + u)
        for _ in range(hp['epochs']):
            perm = torch.randperm(N, generator=g)
            for mb in perm.chunk(hp['minibatches']):
                resp, msg = self.team.logits(F[mb])
                pr = torch.distributions.Categorical(logits=resp)
                lp, ent = pr.log_prob(ACT[mb]), pr.entropy()
                clipped = lambda ratio, a: -torch.min(ratio * a, torch.clamp(ratio, 1 - hp['clip'], 1 + hp['clip']) * a).mean()
                pol = clipped(torch.exp(lp - OLD[mb]), ADV[mb])
                if msg is not None:
                    pm = torch.distributions.Categorical(logits=msg)
                    pol = pol + clipped(torch.exp(pm.log_prob(MSG[mb]) - OLDM[mb]), ADVM[mb])
                    ent = ent + pm.entropy()
                val = ((self.team.values(C[mb]) - RET[mb]) ** 2).mean()
                loss = pol + hp['value_coef'] * val - ent_coef * ent.mean()
                if hp['bc_coef'] > 0:                       # stay close to the teacher (PPO + BC loss)
                    X, Y, Mg = self.demo
                    k = torch.randint(len(X), (len(mb),), generator=g)
                    dr, dm = self.team.logits(X[k])
                    bc = nn.functional.cross_entropy(dr.reshape(-1, NR), Y[k].reshape(-1))
                    if dm is not None:
                        bc = bc + nn.functional.cross_entropy(dm.reshape(-1, NM), Mg[k].reshape(-1))
                    loss = loss + hp['bc_coef'] * bc
                self.opt.zero_grad()
                loss.backward()
                nn.utils.clip_grad_norm_(self.team.parameters(), hp['max_grad_norm'])
                self.opt.step()
        info.update(policy_loss=float(pol), value_loss=float(val), entropy=float(ent.mean()))
        return info

    # ── initialisation by behaviour cloning of a hand-written rule (same teacher for every arm) ──────────
    def demos(self):
        X, Y, Mg = [], [], []
        for _ in range(self.hp['bc_episodes']):
            env = self.new_env()
            while not env.done:
                obs = env.observe()
                acts = MS.policy(env, obs, self.hp['teacher'])
                X.append(np.stack([local_features(o, env.tick) for o in obs]))
                Y.append([a.response for a in acts])
                Mg.append([0 if not a.send else (a.send[0] - z) % A for z, a in enumerate(acts)])
                env.step(acts)
        return torch.as_tensor(np.stack(X)), torch.as_tensor(Y), torch.as_tensor(Mg)

    def behaviour_clone(self):
        X, Y, Mg = self.demos()
        self.demo = (X, Y, Mg)
        opt = torch.optim.Adam([p for a in self.team.actors for p in a.parameters()], lr=self.hp['bc_lr'])
        g = torch.Generator().manual_seed(self.seed + 17)
        ce = nn.CrossEntropyLoss()
        for _ in range(self.hp['bc_epochs']):
            for mb in torch.randperm(len(X), generator=g).split(512):
                resp, msg = self.team.logits(X[mb])
                loss = ce(resp.reshape(-1, NR), Y[mb].reshape(-1))
                if msg is not None:
                    loss = loss + ce(msg.reshape(-1, NM), Mg[mb].reshape(-1))
                opt.zero_grad()
                loss.backward()
                opt.step()
        with torch.no_grad():
            resp, msg = self.team.logits(X)
            acc = float((resp.argmax(-1) == Y).float().mean())
            macc = float((msg.argmax(-1) == Mg).float().mean()) if msg is not None else None
        return dict(bc_samples=len(X), bc_response_accuracy=acc, bc_message_accuracy=macc)

    def value_warmup(self):
        for _ in range(self.hp['value_warmup']):
            b = self.rollout()
            _, ret, _ = self.advantages(b)  # noqa
            T, NE = b['R'].shape
            C = torch.as_tensor(b['C'][:T].reshape(T * NE, A, -1))
            RET = torch.as_tensor(ret.reshape(T * NE, A))
            opt = torch.optim.Adam([p for c in self.team.critics for p in c.parameters()], lr=self.hp['lr'])
            for _ in range(self.hp['epochs']):
                loss = ((self.team.values(C) - RET) ** 2).mean()
                opt.zero_grad()
                loss.backward()
                opt.step()

    def train(self):
        hp = self.hp
        val = eval_bundles(self.fold, 'val')
        best, best_state, curve, t0 = None, None, [], time.time()
        init = {}
        if hp['init'] == 'bc':
            init = self.behaviour_clone()
            self.value_warmup()
            m = evaluate(self.team, val)
            init['clone_select'] = m                    # the cloned teacher: reported, never selected
            curve.append(dict(update=0, score=score(m), P1=m['P1'], E1=m['E1'], depth=m['depth'],
                              cost_per_engaged=m['cost_per_engaged']))
            self.log(f'{self.arm}/{self.fold}/s{self.seed} after BC: P1 {m["P1"]:.3f} E1 {m["E1"]:.2f} '
                     f'(response acc {init["bc_response_accuracy"]:.3f}) {time.time() - t0:.0f}s')
        elif hp['init'] != 'scratch':
            raise ValueError(hp['init'])
        for u in range(hp['updates']):
            b = self.rollout()
            info = self.update(b, u)
            if (u + 1) % hp['eval_every'] == 0 or u == hp['updates'] - 1:
                m = evaluate(self.team, val)
                s = score(m)
                ep = self.episodes[-200:]
                curve.append(dict(update=u + 1, score=s, P1=m['P1'], E1=m['E1'], depth=m['depth'],
                                  cost_per_engaged=m['cost_per_engaged'],
                                  train_E1=float(np.mean([x['E1'] for x in ep])) if ep else None,
                                  train_return=float(np.mean([x['train_return'] for x in ep])) if ep else None,
                                  train_P1=(sum(x['protected'] for x in ep) / max(1, sum(x['eligible'] for x in ep))) if ep else None,
                                  **info))
                if best is None or s > best[0]:
                    best = (s, u + 1, m)
                    best_state = {k: v.clone() for k, v in self.team.state_dict().items()}
                self.log(f'{self.arm}/{self.fold}/s{self.seed} update {u + 1}: val P1 {m["P1"]:.3f} '
                         f'E1 {m["E1"]:.2f} (best {best[2]["P1"]:.3f} @ {best[1]}) {time.time() - t0:.0f}s')
        final_state = {k: v.clone() for k, v in self.team.state_dict().items()}
        return dict(best_update=best[1], select=best[2], select_score=best[0], final=curve[-1], curve=curve, init=init,
                    train_episodes=len(self.episodes), seconds=time.time() - t0), best_state, final_state
