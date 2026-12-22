"""Matched concurrent PPO updates with shared MAPPO or four isolated IPPO learners."""
import copy

import numpy as np
import torch
from torch import nn
import torch.nn.functional as F

import bundles as B
from common import M, S, cells, trainer
from evaluate import key, summarise
from local_concurrent import A, Actors, LocalAdapter, actor_inputs, encoder_cache
from train import cost_factor, eval_thresholds


class EmptyHistory:
    def table(self, spec):
        return None


class Values:
    def __init__(self, width, independent, device):
        self.models = [M.Critic(width).to(device) for _ in range(A if independent else 1)]
        self.norms = [M.ValueNorm() for _ in self.models]

    def predict(self, features):
        if len(self.models) == 1:
            raw = self.models[0](features.flatten(0, 1)).reshape(-1, A)
            norm = self.norms[0]
            out = raw.cpu().numpy()
            return norm.denormalize(out).astype(np.float32) if norm.debias else out
        result = []
        for i, (net, norm) in enumerate(zip(self.models, self.norms, strict=True)):
            out = net(features[:, i]).cpu().numpy()
            result.append(norm.denormalize(out).astype(np.float32) if norm.debias else out)
        return np.stack(result, axis=-1)


def critic_inputs(inputs, envs, independent):
    features = [x.reshape(*x.shape[:2], -1) for x in inputs]
    if not independent:
        shared = np.stack([env.global_critic_inputs() for env in envs])
        features.append(torch.as_tensor(shared, device=features[0].device))
    return torch.cat(features, -1)


def masked_gae(rewards, done, values, last, valid, gamma, lam):
    """Skip final rollout padding without losing the last value bootstrap."""
    adv = np.zeros_like(values)
    carry = np.zeros_like(last)
    next_value = last
    for t in reversed(range(len(rewards))):
        use = valid[t, :, None]
        live = 1 - done[t, :, None]
        estimate = rewards[t, :, None] + gamma * live * next_value - values[t] + gamma * lam * live * carry
        adv[t] = np.where(use, estimate, 0)
        carry = np.where(use, estimate, carry)
        next_value = np.where(use, values[t], next_value)
    return adv, adv + values


def optimize(actor, critic, norm, actor_opt, critic_opt, inputs, features, actions, old_lp, values, adv, returns, hp):
    device = actions.device
    adv = torch.as_tensor(adv, device=device)
    adv = (adv - adv.mean()) / (adv.std(unbiased=False) + 1e-8)
    returns = torch.as_tensor(returns, device=device)
    trainer.update_value_scale(critic, critic_opt, norm, returns)
    old = torch.as_tensor(norm.normalize(values), dtype=torch.float32, device=device)
    target = torch.as_tensor(norm.normalize(returns.cpu().numpy()), dtype=torch.float32, device=device)
    actor.train()
    critic.train()
    for _ in range(hp["ppo_epochs"]):
        order = torch.randperm(len(actions), device=device)
        for ix in trainer.minibatches(order, min(hp["n_minibatch"], len(actions))):
            dist = torch.distributions.Categorical(logits=actor(*(x[ix] for x in inputs)))
            pi_loss = M.clipped_policy_loss(dist.log_prob(actions[ix]), old_lp[ix], adv[ix],
                                            dist.entropy(), hp["clip"], hp["entropy_coef"])
            value = critic(features[ix])
            clipped = old[ix] + (value - old[ix]).clamp(-hp["clip"], hp["clip"])
            raw = F.huber_loss(value, target[ix], delta=hp["huber_delta"], reduction="none")
            clip = F.huber_loss(clipped, target[ix], delta=hp["huber_delta"], reduction="none")
            value_loss = torch.maximum(raw, clip).mean()
            if not torch.isfinite(pi_loss + value_loss):
                raise FloatingPointError("Nonfinite concurrent PPO loss")
            for loss, model, opt in ((pi_loss, actor, actor_opt), (value_loss, critic, critic_opt)):
                opt.zero_grad(set_to_none=True)
                loss.backward()
                nn.utils.clip_grad_norm_(model.parameters(), hp["max_grad_norm"], error_if_nonfinite=True)
                opt.step()


@torch.no_grad()
def evaluate(actor, bank, cfg, rules, bundles, device):
    actor.eval()
    rows = []
    for start in range(0, len(bundles), 64):
        envs = [LocalAdapter(cfg, rules, bank).reset(b) for b in bundles[start:start + 64]]
        alive = envs
        while alive:
            actions = actor(actor_inputs(alive, device)).argmax(-1).cpu().numpy()
            for env, action in zip(alive, actions, strict=True):
                env.step(action)
            alive = [e for e in alive if not e.done]
        rows.extend(e.row() for e in envs)
    return rows


def train(encoder, fold, seed, device, independent, budget, hp, select_repeats, progress):
    torch.manual_seed(seed)
    cfg, _ = cells.config()
    rules = S.PRIMARY_RULES
    if rules.k != 1:
        raise ValueError("The pilot requires K=1")
    bank = encoder_cache(encoder, device)
    actor = Actors(independent, encoder).to(device)
    source = B.TrainBundles(cells.P.runs(fold, "train"), seed, cfg, EmptyHistory(), max_offset=0)
    envs = [LocalAdapter(cfg, rules, bank).reset(source.next()[0]) for _ in range(hp["n_envs"])]
    costs = envs[0].env.costs.copy()
    val = B.validation_bundles(fold, seed, select_repeats, B.SELECT_SEED, cfg, max_offset=0)
    features = critic_inputs(actor_inputs(envs, device), envs, independent)
    values = Values(features.shape[-1], independent, device)
    opt_a = [torch.optim.Adam(net.parameters(), lr=hp["lr"], eps=1e-5) for net in actor]
    opt_c = [torch.optim.Adam(net.parameters(), lr=hp["lr"], eps=1e-5) for net in values.models]
    thresholds = iter(eval_thresholds(budget, hp["n_evals"]))
    next_check = next(thresholds)
    curve, commands, update = [], 0, 0
    best = None

    def exhausted():
        left = budget - commands
        return left == 0 or (left == 1 and not any(len(env.env.active()) == 1 for env in envs))

    while commands < budget:
        update += 1
        for env in envs:
            env.env.costs = costs * cost_factor(commands, budget)
        trajectory = []
        actor.eval()
        for model in values.models:
            model.eval()
        with torch.no_grad():
            for _ in range(hp["rollout_len"]):
                remainder = budget - commands
                valid = np.zeros(len(envs), bool)
                for i, env in enumerate(envs):
                    count = len(env.env.active())
                    if 0 < count <= remainder:
                        valid[i] = True
                        remainder -= count
                if not valid.any():
                    break
                x = actor_inputs(envs, device)
                c = critic_inputs(x, envs, independent)
                distribution = torch.distributions.Categorical(logits=actor(x))
                act = distribution.sample()
                lp = distribution.log_prob(act)
                v = values.predict(c)
                rewards = np.zeros(len(envs), np.float32)
                done = np.zeros(len(envs), np.float32)
                for i, (env, a) in enumerate(zip(envs, act.cpu().numpy(), strict=True)):
                    if valid[i]:
                        rewards[i], done[i], count = env.step(a)
                        commands += count
                        if done[i]:
                            env.reset(source.next()[0])
                if commands != budget - remainder:
                    raise ValueError("Processed-command accounting differs")
                trajectory.append((x, c, act, lp, v, rewards, done, valid))
                if exhausted():
                    break
            last_inputs = actor_inputs(envs, device)
            last = values.predict(critic_inputs(last_inputs, envs, independent))
        if not trajectory:
            break
        x, c, act, lp, v, rewards, done, valid = zip(*trajectory, strict=True)
        x = [torch.stack(items) for items in zip(*x, strict=True)]
        c, act, lp = map(torch.stack, (c, act, lp))
        v, rewards, done, valid = map(np.stack, (v, rewards, done, valid))
        adv, ret = masked_gae(rewards, done, v, last, valid, hp["gamma"], hp["gae_lambda"])
        if independent:
            groups = [(valid, i) for i in range(A)]
        else:
            groups = [(np.broadcast_to(valid[..., None], v.shape).copy(), slice(None))]
        for j, (mask, agent) in enumerate(groups):
            ix = torch.as_tensor(mask, device=device)
            optimize(actor[j], values.models[j], values.norms[j], opt_a[j], opt_c[j],
                     [tensor[:, :, agent][ix] for tensor in x], c[:, :, agent][ix], act[:, :, agent][ix],
                     lp[:, :, agent][ix], v[:, :, agent][mask], adv[:, :, agent][mask], ret[:, :, agent][mask], hp)
        progress(phase="training", update=update, commands=commands, budget=budget)
        if commands >= next_check or exhausted():
            while commands >= next_check:
                next_check = next(thresholds, budget + 1)
            summary = summarise(evaluate(actor, bank, cfg, rules, val, device))
            curve.append(dict(update=update, commands=commands, summary=summary))
            if best is None or key(summary) > best[0]:
                best = key(summary), copy.deepcopy(actor.state_dict()), update
        if exhausted():
            break
    if best is None or commands < budget - 1:
        raise ValueError("Missing selected policy or command budget was not reached")
    actor.load_state_dict(best[1])
    return actor, bank, dict(commands=commands, selected_update=best[2], curve=curve)
