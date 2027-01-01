"""v1 GMU, PPO, GAE and PopArt value normalization; four truly separate IPPO learners."""
import copy
import random
import numpy as np
import torch
from torch import nn
from common import C, A, H, HP
from world import D, BASE_D, LOCAL, EXTRA, CENTRAL


class Actor(nn.Module):
    def __init__(self, model, history):
        super().__init__()
        self.base = C.build_actor('gmu' if history else 'gmu_no_history')
        self.base.configure_reliability(model)
        self.endpoint_head = nn.Linear(EXTRA, E_ACTIONS)
        nn.init.zeros_(self.endpoint_head.weight)
        nn.init.zeros_(self.endpoint_head.bias)

    def forward(self, x):
        return self.base(x[:, :LOCAL], x[:, LOCAL:LOCAL + H], recent=x[:, BASE_D - 1]) + self.endpoint_head(x[:, BASE_D:])


E_ACTIONS = C.E.N_ACTIONS


class Learners:
    def __init__(self, name, seed, device, model, history=True):
        if name not in ('MAPPO_CF', 'independent_IPPO'):
            raise ValueError(name)
        self.central = self.cf = name == 'MAPPO_CF'
        self.device, self.name = device, name
        # Identical initial actor logits for both arms/all agents, but no shared IPPO storage.
        with torch.random.fork_rng():
            torch.manual_seed(seed)
            template = Actor(model, history)
        n = 1 if self.central else A
        self.actors = nn.ModuleList([copy.deepcopy(template).to(device) for _ in range(n)])
        with torch.random.fork_rng():
            torch.manual_seed(7000 + seed)
            critic = C.M.Critic(CENTRAL if self.central else D)
        self.critics = nn.ModuleList([copy.deepcopy(critic).to(device) for _ in range(n)])
        self.oa = [torch.optim.Adam(a.parameters(), lr=HP['lr'], eps=1e-5) for a in self.actors]
        self.oc = [torch.optim.Adam(c.parameters(), lr=HP['lr'], eps=1e-5) for c in self.critics]
        self.norms = [C.M.ValueNorm() for _ in range(n)]
        # Each optimizer's shuffles have their own RNG, so another agent cannot change its batches.
        self.rngs = [np.random.default_rng(92000 + seed + i) for i in range(n)]

    def tensor(self, x):
        return torch.as_tensor(np.asarray(x), dtype=torch.float32, device=self.device)

    @torch.no_grad()
    def actions(self, x, greedy=False):
        self.actors.eval()
        if self.central:
            logits = self.actors[0](self.tensor(x.reshape(-1, D))).reshape(len(x), A, -1)
        else:
            logits = torch.stack([self.actors[i](self.tensor(x[:, i])) for i in range(A)], 1)
        dist = torch.distributions.Categorical(logits=logits)
        a = logits.argmax(-1) if greedy else dist.sample()
        return a.cpu().numpy(), dist.log_prob(a).cpu().numpy()

    @torch.no_grad()
    def values(self, x):
        self.critics.eval()
        if self.central:
            v = self.critics[0](self.tensor(x.reshape(-1, x.shape[-1]))).cpu().numpy().reshape(len(x), A)
            return np.asarray(self.norms[0].denormalize(v) if self.norms[0].debias > 0 else v, np.float32)
        result = []
        for i in range(A):
            v = self.critics[i](self.tensor(x[:, i])).cpu().numpy()
            result.append(self.norms[i].denormalize(v) if self.norms[i].debias > 0 else v)
        return np.stack(result, -1).astype(np.float32)

    def state(self):
        return copy.deepcopy(dict(actors=self.actors.state_dict(), critics=self.critics.state_dict(), norms=self.norms))

    def load(self, s):
        self.actors.load_state_dict(s['actors'])
        self.critics.load_state_dict(s['critics'])
        self.norms = copy.deepcopy(s['norms'])


def seed_all(seed):
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(39000 + seed)


def collect(net, envs, source, steps):
    b = {k: [] for k in ('x', 'c', 'act', 'exe', 'logp', 'v', 'vn', 'r', 'done', 'cf')}
    commands = branches = 0
    for _ in range(steps):
        x = np.stack([e.local() for e in envs])
        c = np.stack([e.critic_inputs(net.central) for e in envs])
        a, lp = net.actions(x)
        v = net.values(c)
        if net.cf:
            rr, dd, cc = [], [], []
            for k, e in enumerate(envs):
                rrow, drow, crow = [], [], []
                for i in range(A):
                    shadow = e.clone()
                    alt = a[k].copy(); alt[i] = 0
                    r, d, _ = shadow.step(alt)
                    rrow.append(r); drow.append(d); crow.append(shadow.critic_inputs(True)[i])
                    branches += 1
                rr.append(rrow); dd.append(drow); cc.append(crow)
            bv = net.values(np.asarray(cc))
        rewards, dones, executed, nc = [], [], [], []
        for k, e in enumerate(envs):
            r, d, info = e.step(a[k])
            rewards.append(r); dones.append(d); executed.append(info['executed'])
            nc.append(e.critic_inputs(net.central)); commands += len(info['streams'])
        vn = net.values(np.asarray(nc))
        cf = np.zeros_like(v)
        if net.cf:
            cf = np.asarray(rewards)[:, None] - rr + HP['gamma'] * (
                (1 - np.asarray(dones)[:, None]) * vn - (1 - np.asarray(dd)) * bv)
        for k, val in dict(x=x, c=c, act=a, exe=executed, logp=lp, v=v, vn=vn,
                           r=rewards, done=dones, cf=cf).items():
            b[k].append(val)
        for k, done in enumerate(dones):
            if done:
                envs[k].reset(source.next())
    return {k: np.asarray(v) for k, v in b.items()}, commands, branches


def update_agent(net, index, x, c, actions, logp, old_values, advantages, returns):
    """Inputs here contain ONLY this agent's samples for IPPO. No cross-agent normalization."""
    actor, critic, norm = net.actors[index], net.critics[index], net.norms[index]
    x, c = net.tensor(x), net.tensor(c)
    act = torch.as_tensor(actions, dtype=torch.long, device=net.device)
    logp, target = net.tensor(logp), net.tensor(returns)
    C.T.update_value_scale(critic, net.oc[index], norm, target)
    old = net.tensor(norm.normalize(old_values)); target = net.tensor(norm.normalize(returns))
    ad = net.tensor(advantages)
    ad = (ad - ad.mean()) / (ad.std(unbiased=False) + 1e-8)
    actor.train(); critic.train(); stats = []
    for _ in range(HP['ppo_epochs']):
        for arr in np.array_split(net.rngs[index].permutation(len(act)), HP['n_minibatch']):
            ix = torch.as_tensor(arr, device=net.device)
            dist = torch.distributions.Categorical(logits=actor(x[ix]))
            loss = C.M.clipped_policy_loss(dist.log_prob(act[ix]), logp[ix], ad[ix], dist.entropy(), HP['clip'], HP['entropy_coef'])
            net.oa[index].zero_grad(set_to_none=True); loss.backward()
            ga = nn.utils.clip_grad_norm_(actor.parameters(), HP['max_grad_norm']); net.oa[index].step()
            value = critic(c[ix]); clipped = old[ix] + (value - old[ix]).clamp(-HP['clip'], HP['clip'])
            lv = torch.maximum(nn.functional.huber_loss(value, target[ix], delta=HP['huber_delta'], reduction='none'),
                               nn.functional.huber_loss(clipped, target[ix], delta=HP['huber_delta'], reduction='none')).mean()
            net.oc[index].zero_grad(set_to_none=True); lv.backward()
            gc = nn.utils.clip_grad_norm_(critic.parameters(), HP['max_grad_norm']); net.oc[index].step()
            row = [float(loss.detach()), float(lv.detach()), float(ga), float(gc), float(dist.entropy().mean().detach())]
            if not np.isfinite(row).all():
                raise FloatingPointError('Nonfinite PPO update')
            stats.append(row)
    var = np.var(returns)
    return dict(zip(('policy_loss', 'value_loss', 'actor_gradient', 'critic_gradient', 'entropy'), np.mean(stats, 0).tolist()),
                explained_variance=float(1 - np.var(returns - old_values) / var) if var > 1e-12 else None,
                samples=len(actions), advantage_mean=float(np.mean(advantages)), value_mean=norm.stats()[0])


def update(net, b):
    adv, ret = C.M.compute_gae(b['r'], b['done'], b['v'], b['vn'][-1], HP['gamma'], HP['gae_lambda'])
    if net.cf:
        adv = b['cf']
    stats = []
    for i in range(len(net.actors)):
        def take(x):
            return x if net.central else x[:, :, i]
        stats.append(update_agent(net, i, take(b['x']).reshape(-1, D),
            take(b['c']).reshape(-1, b['c'].shape[-1]), take(b['act']).ravel(), take(b['logp']).ravel(),
            take(b['v']).ravel(), take(adv).ravel(), take(ret).ravel()))
    return dict(agents=stats, proposed=np.bincount(b['act'].ravel(), minlength=6).tolist(),
                executed=np.bincount(b['exe'].ravel(), minlength=6).tolist(),
                mean_team_reward=float(b['r'].mean()),
                cf_mean=float(b['cf'].mean()) if net.cf else None)
