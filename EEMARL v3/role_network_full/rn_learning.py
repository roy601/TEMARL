"""v1 learners, counterfactual credit, BC-anchored PPO update and evaluation (forked from aarf_v1_pilot/learning.py
and aarf_bc_pilot/warm.py, unchanged except for the corrected world and the evaluation-world argument).

One shared GatedActor and one shared critic (parameter sharing). v1_MAPPO*: the critic reads the privileged global
state; v1_IPPO*: a local critic. *_CF: the actor advantage is the one-step counterfactual difference against the
same tick with this honeypot ordinary (silent, no preparation), bootstrapped by the critic.
"""
import copy
import random
import numpy as np
import torch
from torch import nn

from rn_common import A, H, CFG, HP, M, T, sha, build_actor
from rn_world import D, GDIM, LOCAL, Network
from rn_rules import aggregate, save_rows, load_rows  # noqa: F401  (re-exported)

BC = CFG['bc']


class Learners:
    """v1 shared GatedActor/Critic and one optimizer each."""
    def __init__(self, arm, seed, device, model):
        if arm not in CFG['arms']:
            raise ValueError(arm)
        self.arm = arm; self.central = 'MAPPO' in arm; self.cf = arm.endswith('_CF'); self.device = device
        torch.manual_seed(seed)
        actor = build_actor('gmu').to(device)
        actor.configure_reliability(model)
        critic = M.Critic(GDIM + H + A if self.central else LOCAL + H).to(device)
        self.actors = nn.ModuleList([actor]); self.critics = nn.ModuleList([critic])
        self.oa = [torch.optim.Adam(actor.parameters(), lr=HP['lr'], eps=1e-5)]
        self.oc = [torch.optim.Adam(critic.parameters(), lr=HP['lr'], eps=1e-5)]
        self.vnorm = M.ValueNorm()

    def tensor(self, x): return torch.as_tensor(np.asarray(x), dtype=torch.float32, device=self.device)

    @torch.no_grad()
    def actions(self, x, greedy=False):
        self.actors.eval()
        NE = len(x); q = self.tensor(x.reshape(-1, D))
        logits = self.actors[0](q[:, :LOCAL], q[:, LOCAL:LOCAL + H], recent=q[:, -1])
        dist = torch.distributions.Categorical(logits=logits)
        a = logits.argmax(-1) if greedy else dist.sample()
        return a.cpu().numpy().reshape(NE, A), dist.log_prob(a).cpu().numpy().reshape(NE, A)

    @torch.no_grad()
    def probabilities(self, x):
        """Action probabilities and the GMU state weight g (1 - g = weight on history) for one tick."""
        self.actors.eval(); q = self.tensor(x.reshape(-1, D))
        logits, g = self.actors[0](q[:, :LOCAL], q[:, LOCAL:LOCAL + H], return_gate=True, recent=q[:, -1])
        return logits.softmax(-1).cpu().numpy(), g.mean(-1).cpu().numpy()

    @torch.no_grad()
    def values(self, x):
        self.critics.eval()
        NE = len(x); v = self.critics[0](self.tensor(x.reshape(-1, x.shape[-1]))).cpu().numpy().reshape(NE, A)
        return np.asarray(self.vnorm.denormalize(v), np.float32) if self.vnorm.debias > 0 else v

    def state(self):
        return dict(actors=copy.deepcopy(self.actors.state_dict()), critics=copy.deepcopy(self.critics.state_dict()),
                    vnorm=copy.deepcopy(self.vnorm))

    def load(self, s):
        self.actors.load_state_dict(s['actors']); self.critics.load_state_dict(s['critics'])
        self.vnorm = copy.deepcopy(s['vnorm'])


def logits(actor, x):
    return actor(x[:, :LOCAL], x[:, LOCAL:LOCAL + H], recent=x[:, -1])


def cf_credit(reward, baseline_reward, done, baseline_done, next_value, baseline_value, gamma):
    return (np.asarray(reward)[:, None] - np.asarray(baseline_reward) + gamma * (
        (1 - np.asarray(done)[:, None]) * next_value - (1 - np.asarray(baseline_done)) * baseline_value))


def collect(learners, envs, source, steps):
    buf = {k: [] for k in ('x', 'c', 'act', 'exe', 'transfers', 'logp', 'v', 'vn', 'r', 'done', 'cf',
                           'immediate', 'bootstrap')}
    commands = branches = 0
    for _ in range(steps):
        x = np.stack([e.local() for e in envs])
        c = np.stack([e.critic_inputs(learners.central) for e in envs])
        act, lp = learners.actions(x)
        v = learners.values(c)
        cf_rewards, cf_done, cf_c = [], [], []
        if learners.cf:
            for k, e in enumerate(envs):
                rr, dd, cc = [], [], []
                for i in range(A):
                    shadow = e.clone()
                    alternate = act[k].copy(); alternate[i] = 0  # ordinary, silent, no preparation
                    r, d, _ = shadow.step(alternate)
                    rr.append(r); dd.append(d)
                    cc.append(shadow.critic_inputs(learners.central)[i])
                    branches += 1
                cf_rewards.append(rr); cf_done.append(dd); cf_c.append(cc)
            cf_values = learners.values(np.asarray(cf_c))
        rewards, dones, nc, exe, transfers = [], [], [], [], []
        for k, e in enumerate(envs):
            r, d, info = e.step(act[k])
            commands += len(info['streams'])
            rewards.append(r); dones.append(d)
            exe.append(info['executed']); transfers.append(info['transfers'])
            nc.append(e.critic_inputs(learners.central))
        vn = learners.values(np.asarray(nc))
        difference = np.zeros_like(v); immediate = np.zeros_like(v); bootstrap = np.zeros_like(v)
        if learners.cf:
            difference = cf_credit(rewards, cf_rewards, dones, cf_done, vn, cf_values, CFG['gamma'])
            immediate = np.asarray(rewards)[:, None] - np.asarray(cf_rewards)
            bootstrap = CFG['gamma'] * ((1 - np.asarray(dones)[:, None]) * vn - (1 - np.asarray(cf_done)) * cf_values)
            if not np.allclose(difference, immediate + bootstrap, rtol=0, atol=1e-7):
                raise RuntimeError('CF decomposition')
        for key, val in [('x', x), ('c', c), ('act', act), ('logp', lp), ('v', v), ('vn', vn), ('r', rewards),
                         ('done', dones), ('cf', difference), ('immediate', immediate), ('bootstrap', bootstrap),
                         ('exe', exe), ('transfers', transfers)]:
            buf[key].append(val)
        for k, d in enumerate(dones):
            if d:
                envs[k].reset(source.next())
    return {k: np.asarray(v) for k, v in buf.items()}, commands, branches


def coefficient(u, total):
    """KL(start || policy) weight: 1 at the start, 0 after release_fraction of the updates."""
    return BC['anchor'] * max(0., 1. - u / (total * BC['release_fraction']))


def branches_by_action(b):
    out = {}
    for a in range(6):
        idx = b['act'] == a
        out[str(a)] = {'count': int(idx.sum())}
        for name in ('immediate', 'bootstrap'):
            values = b[name][idx]
            out[str(a)][name] = dict(mean=float(values.mean()), mean_abs=float(abs(values).mean())) if len(values) else None
    return out


def update(learners, b, anchor, u, total):
    """v1 GAE/PPO (clipped policy loss, normalized clipped Huber value loss) + KL anchor to the BC start;
    the actor is frozen for the first `warmup` updates (critic warm-up)."""
    kl_weight = coefficient(u, total)
    train_actor = u >= BC['warmup']
    adv, ret = M.compute_gae(b['r'], b['done'], b['v'], b['vn'][-1], HP['gamma'], HP['gae_lambda'])
    if learners.cf:
        adv = b['cf']
    x = learners.tensor(b['x'].reshape(-1, D)); c = learners.tensor(b['c'].reshape(-1, b['c'].shape[-1]))
    act = torch.as_tensor(b['act'].reshape(-1), device=learners.device)
    logp = learners.tensor(b['logp'].reshape(-1)); target = learners.tensor(ret.reshape(-1))
    actor, critic = learners.actors[0], learners.critics[0]
    T.update_value_scale(critic, learners.oc[0], learners.vnorm, target)
    old = learners.tensor(learners.vnorm.normalize(b['v'].reshape(-1)))
    target = learners.tensor(learners.vnorm.normalize(ret.reshape(-1)))
    ad = learners.tensor(adv.reshape(-1)); ad = (ad - ad.mean()) / (ad.std() + 1e-8)
    with torch.no_grad():
        ref = torch.distributions.Categorical(logits=logits(anchor, x)).logits
    actor.train(); critic.train(); stats = []
    for _ in range(HP['ppo_epochs']):
        for ix in T.minibatches(torch.randperm(len(act), device=learners.device), HP['n_minibatch']):
            dist = torch.distributions.Categorical(logits=actor(x[ix, :LOCAL], x[ix, LOCAL:LOCAL + H], recent=x[ix, -1]))
            loss = M.clipped_policy_loss(dist.log_prob(act[ix]), logp[ix], ad[ix], dist.entropy(), HP['clip'],
                                         HP['entropy_coef'])
            kl = (ref[ix].exp() * (ref[ix] - dist.logits)).sum(-1).mean()
            loss = loss + kl_weight * kl
            ga = 0.
            if train_actor:
                learners.oa[0].zero_grad(set_to_none=True); loss.backward()
                ga = nn.utils.clip_grad_norm_(actor.parameters(), HP['max_grad_norm']); learners.oa[0].step()
            value = critic(c[ix]); vc = old[ix] + (value - old[ix]).clamp(-HP['clip'], HP['clip'])
            lv = torch.maximum(torch.nn.functional.huber_loss(value, target[ix], delta=HP['huber_delta'], reduction='none'),
                               torch.nn.functional.huber_loss(vc, target[ix], delta=HP['huber_delta'], reduction='none')).mean()
            learners.oc[0].zero_grad(set_to_none=True); lv.backward()
            gc = nn.utils.clip_grad_norm_(critic.parameters(), HP['max_grad_norm']); learners.oc[0].step()
            lp = dist.log_prob(act[ix]); ratio = (lp - logp[ix]).exp()
            row = [float(loss.detach()), float(lv.detach()), float(ga), float(gc), float(dist.entropy().mean().detach()),
                   float((logp[ix] - lp).mean().detach()), float(((ratio - 1).abs() > HP['clip']).float().mean().detach()),
                   float(kl.detach())]
            if not np.isfinite(row).all():
                raise FloatingPointError('Invalid PPO update')
            stats.append(row)
    result = dict(zip(('actor_loss', 'value_loss', 'actor_gradient', 'critic_gradient', 'entropy', 'approx_kl',
                       'clip_fraction', 'kl_start'), np.mean(stats, axis=0).tolist()))
    var = float(np.var(ret)); result['explained_variance'] = float(1 - np.var(ret - b['v']) / var) if var > 1e-12 else None
    result.update(kl_weight=kl_weight, actor_trained=train_actor)
    if learners.cf:
        result['cf_by_response'] = branches_by_action(b)
    return result


def evaluate(learners, bank, bundles, mute=False, handoffs=True, rules=None):
    """Greedy policy on fixed bundles. rules: an evaluation-only world (stress test); None = corrected world."""
    rows = []
    e = Network(bank, messages=not mute, handoffs=handoffs, rules=rules)
    for bundle in bundles:
        e.reset(bundle)
        while not e.done:
            a, _ = learners.actions(e.local()[None], greedy=True)
            e.step(a[0])
        rows.append(dict(e.summary(), runs=[s.run_id for s in bundle[0]], offsets=list(bundle[1])))
    return rows


def torch_save(path, obj):
    from pathlib import Path
    path = Path(path); path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix('.tmp')
    torch.save(obj, tmp); tmp.replace(path)
    path.with_suffix(path.suffix + '.sha256').write_text(sha(path), encoding='utf-8')


def checked_load(path):
    from pathlib import Path
    path = Path(path)
    if path.with_suffix(path.suffix + '.sha256').read_text(encoding='utf-8').strip() != sha(path):
        raise RuntimeError('Checkpoint integrity failure: ' + str(path))
    return torch.load(path, map_location='cpu', weights_only=False)


def seed_all(seed):
    np.random.seed(seed); random.seed(seed); torch.manual_seed(39000 + seed)
