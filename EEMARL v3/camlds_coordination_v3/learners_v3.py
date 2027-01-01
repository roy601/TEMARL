"""Three learners for the version-3 world. `central` and `cf` are separate flags (the parent coupled them).

  MAPPO     central=True  cf=False  one shared actor, centralized critic, standard team GAE actor advantage
  MAPPO_CF  central=True  cf=True   the same actor/critic architecture and settings, counterfactual actor advantage
  IPPO      central=False cf=False  four separate actors, local critics, optimizers, value norms and minibatch RNGs

All actors read the same permitted local row (world.local()); only MAPPO critics read the declared global state.
Initial actor weights are identical across the three arms for a seed; the two MAPPO arms also share initial critics.
CF branches (MAPPO_CF only) clone the world, set one agent's proposal to ordinary (0) and step the clone. The real
world constraints are never bypassed: when a reservation overwrites the alternative, the branch is recorded as
overwritten, and when the branch's executed joint action equals the real one it is recorded as zero-effect (its
credit is exactly zero by construction).
"""
import copy
from collections import Counter
import numpy as np
import torch
from torch import nn
import world_v3 as W                                   # first: puts the parent folders on sys.path
import common                                          # camlds_diagnostic (read-only import)

C, A, H, HP = common.C, common.A, common.H, common.HP
LEARNERS = ('MAPPO', 'MAPPO_CF', 'IPPO')
FLAGS = {'MAPPO': (True, False), 'MAPPO_CF': (True, True), 'IPPO': (False, False)}


class Actor(nn.Module):
    """Parent actor (v1 GMU + zero-initialized endpoint head) plus zero-initialized profile heads when profiles exist.
    Parameters are created in the parent order first, so the base initialization equals the parent's for a seed."""

    def __init__(self, model, history, n_actions, d):
        super().__init__()
        self.base = C.build_actor('gmu' if history else 'gmu_no_history')
        self.base.configure_reliability(model)
        self.endpoint_head = nn.Linear(W.EXTRA, 6)
        nn.init.zeros_(self.endpoint_head.weight); nn.init.zeros_(self.endpoint_head.bias)
        self.px = d - W.D_DIAG
        self.n_actions = n_actions
        if self.px:
            self.px_head = nn.Linear(self.px, 6)
            self.profile_head = nn.Linear(W.EXTRA + self.px, n_actions - 6)
            for layer in (self.px_head, self.profile_head):
                nn.init.zeros_(layer.weight); nn.init.zeros_(layer.bias)

    def forward(self, x):
        base = self.base(x[:, :W.LOCAL], x[:, W.LOCAL:W.LOCAL + H], recent=x[:, W.BASE_D - 1]) \
            + self.endpoint_head(x[:, W.BASE_D:W.D_DIAG])
        if not self.px:
            return base
        return torch.cat([base + self.px_head(x[:, W.D_DIAG:]), self.profile_head(x[:, W.BASE_D:])], -1)


class Learners:
    def __init__(self, name, seed, device, model, history, profiles):
        if name not in LEARNERS:
            raise ValueError(name)
        self.name, self.device = name, device
        self.central, self.cf = FLAGS[name]
        self.n_actions, self.D, self.CENTRAL = W.dims(profiles)
        with torch.random.fork_rng():
            torch.manual_seed(seed)
            template = Actor(model, history, self.n_actions, self.D)
        n = 1 if self.central else A
        self.actors = nn.ModuleList([copy.deepcopy(template).to(device) for _ in range(n)])
        with torch.random.fork_rng():
            torch.manual_seed(7000 + seed)
            critic = C.M.Critic(self.CENTRAL if self.central else self.D)
        self.critics = nn.ModuleList([copy.deepcopy(critic).to(device) for _ in range(n)])
        self.oa = [torch.optim.Adam(a.parameters(), lr=HP['lr'], eps=1e-5) for a in self.actors]
        self.oc = [torch.optim.Adam(c.parameters(), lr=HP['lr'], eps=1e-5) for c in self.critics]
        self.norms = [C.M.ValueNorm() for _ in range(n)]
        self.rngs = [np.random.default_rng(92000 + seed + i) for i in range(n)]

    def tensor(self, x):
        return torch.as_tensor(np.asarray(x), dtype=torch.float32, device=self.device)

    @torch.no_grad()
    def logits(self, x):
        self.actors.eval()
        if self.central:
            return self.actors[0](self.tensor(x.reshape(-1, self.D))).reshape(len(x), A, -1)
        return torch.stack([self.actors[i](self.tensor(x[:, i])) for i in range(A)], 1)

    @torch.no_grad()
    def actions(self, x, greedy=False):
        logits = self.logits(x)
        dist = torch.distributions.Categorical(logits=logits)
        a = logits.argmax(-1) if greedy else dist.sample()
        return a.cpu().numpy(), dist.log_prob(a).cpu().numpy()

    @torch.no_grad()
    def values(self, c):
        self.critics.eval()
        if self.central:
            v = self.critics[0](self.tensor(c.reshape(-1, c.shape[-1]))).cpu().numpy().reshape(len(c), A)
            return np.asarray(self.norms[0].denormalize(v) if self.norms[0].debias > 0 else v, np.float32)
        out = []
        for i in range(A):
            v = self.critics[i](self.tensor(c[:, i])).cpu().numpy()
            out.append(self.norms[i].denormalize(v) if self.norms[i].debias > 0 else v)
        return np.stack(out, -1).astype(np.float32)

    def state(self):
        return copy.deepcopy(dict(actors=self.actors.state_dict(), critics=self.critics.state_dict(), norms=self.norms))

    def load(self, s):
        self.actors.load_state_dict(s['actors']); self.critics.load_state_dict(s['critics'])
        self.norms = copy.deepcopy(s['norms'])

    def structure(self):
        return dict(name=self.name, central_critic=self.central, counterfactual=self.cf,
                    shared_actor=len(self.actors) == 1, actors=len(self.actors), critics=len(self.critics),
                    optimizers=len(self.oa) + len(self.oc), value_norms=len(self.norms),
                    actor_parameters=[sum(p.numel() for p in a.parameters()) for a in self.actors],
                    critic_parameters=[sum(p.numel() for p in c.parameters()) for c in self.critics],
                    actor_input=self.D, critic_input=self.CENTRAL if self.central else self.D, actions=self.n_actions)


def collect(net, envs, source, steps):
    keys = ('x', 'c', 'act', 'exe', 'logp', 'v', 'vn', 'r', 'done', 'cf', 'cf_noop')
    b = {k: [] for k in keys}
    stats = Counter()
    for _ in range(steps):
        x = np.stack([e.local() for e in envs])
        c = np.stack([e.critic_inputs(net.central) for e in envs])
        a, lp = net.actions(x)
        v = net.values(c)
        alt_exec = None
        if net.cf:
            rr, dd, cc, alt_exec = [], [], [], []
            for k, e in enumerate(envs):
                rrow, drow, crow, erow = [], [], [], []
                for i in range(A):
                    shadow = e.clone()
                    alt = a[k].copy(); alt[i] = 0
                    r, d, info = shadow.step(alt)
                    rrow.append(r); drow.append(d); crow.append(shadow.critic_inputs(True)[i]); erow.append(info['executed'])
                    stats['cf_branches'] += 1
                    stats['cf_alternative_overwritten'] += int(info['executed'][i] != 0)
                rr.append(rrow); dd.append(drow); cc.append(crow); alt_exec.append(erow)
            bv = net.values(np.asarray(cc))
        rewards, dones, executed, nc = [], [], [], []
        for k, e in enumerate(envs):
            r, d, info = e.step(a[k])
            rewards.append(r); dones.append(d); executed.append(info['executed'])
            nc.append(e.critic_inputs(net.central)); stats['commands'] += len(info['streams'])
            stats['proposal_overwritten'] += int(sum(p != q for p, q in zip(a[k], info['executed'])))
        vn = net.values(np.asarray(nc))
        cf = np.zeros_like(v); noop = np.zeros(v.shape, bool)
        if net.cf:
            cf = np.asarray(rewards)[:, None] - rr + HP['gamma'] * (
                (1 - np.asarray(dones)[:, None]) * vn - (1 - np.asarray(dd)) * bv)
            for k in range(len(envs)):
                for i in range(A):
                    noop[k, i] = alt_exec[k][i] == executed[k]
                    stats['cf_zero_effect'] += int(noop[k, i])
                    stats['cf_zero_effect_overwritten'] += int(noop[k, i] and alt_exec[k][i][i] != 0)
        for k, val in dict(x=x, c=c, act=a, exe=executed, logp=lp, v=v, vn=vn, r=rewards, done=dones,
                           cf=cf, cf_noop=noop).items():
            b[k].append(val)
        for k, done in enumerate(dones):
            if done:
                envs[k].reset(source.next())
    return {k: np.asarray(v) for k, v in b.items()}, dict(stats)


def update_agent(net, index, x, c, actions, logp, old_values, advantages, returns):
    """Inputs contain ONLY this agent's samples for IPPO. No cross-agent normalization."""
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


def advantages(net, b):
    adv, ret = C.M.compute_gae(b['r'], b['done'], b['v'], b['vn'][-1], HP['gamma'], HP['gae_lambda'])
    return (b['cf'] if net.cf else adv), ret


def update(net, b):
    adv, ret = advantages(net, b)
    stats = []
    for i in range(len(net.actors)):
        def take(x):
            return x if net.central else x[:, :, i]
        stats.append(update_agent(net, i, take(b['x']).reshape(-1, net.D),
            take(b['c']).reshape(-1, b['c'].shape[-1]), take(b['act']).ravel(), take(b['logp']).ravel(),
            take(b['v']).ravel(), take(adv).ravel(), take(ret).ravel()))
    return dict(agents=stats, proposed=np.bincount(b['act'].ravel(), minlength=net.n_actions).tolist(),
                executed=np.bincount(b['exe'].ravel(), minlength=net.n_actions).tolist(),
                mean_team_reward=float(b['r'].mean()),
                cf_mean=float(b['cf'].mean()) if net.cf else None,
                cf_zero_effect_share=float(b['cf_noop'].mean()) if net.cf else None)
