"""Four local PPO learners sharing only the frozen feature extractor and team reward."""
from __future__ import annotations

import pickle

import numpy as np
import torch
import torch.nn.functional as F
from torch import nn

import run_strict as pilot
from eemarl.envs.env import E
from eemarl.fusion.reliability import RecentError
from strict_observation import EncoderCache, LocalEpisodes, evaluate
from strict_train import M, Interrupted, _rng_state, _set_rng_state, minibatches, update_value_scale

LOCAL_VALUE_DIM = E.LOCAL_DIM + M.H_DIM + 1


class Actors(nn.ModuleList):
    def __init__(self, fusion):
        super().__init__(pilot.build_actor(fusion) for _ in range(E.N_AGENTS))

    def forward(self, local, history, *, recent):
        # evaluate supplies env-major rows; each module sees only its own column.
        logits = [actor(local[i::E.N_AGENTS], history[i::E.N_AGENTS], recent=recent[i::E.N_AGENTS])
                  for i, actor in enumerate(self)]
        return torch.stack(logits, dim=1).flatten(0, 1)


class LocalPPO:
    def __init__(self, actor, device, hp, seed):
        self.actor = actor
        self.critic = M.Critic(LOCAL_VALUE_DIM).to(device)
        self.opt_a = torch.optim.Adam(actor.parameters(), lr=hp["lr"], eps=1e-5)
        self.opt_c = torch.optim.Adam(self.critic.parameters(), lr=hp["lr"], eps=1e-5)
        self.norm = M.ValueNorm()
        self.rng = torch.Generator(device=device).manual_seed(seed)

    def save(self):
        return dict(critic=self.critic.state_dict(), opt_a=self.opt_a.state_dict(),
                    opt_c=self.opt_c.state_dict(), norm=self.norm, rng=self.rng.get_state())

    def restore(self, state):
        self.critic.load_state_dict(state["critic"])
        self.opt_a.load_state_dict(state["opt_a"])
        self.opt_c.load_state_dict(state["opt_c"])
        self.norm = state["norm"]
        self.rng.set_state(state["rng"])

    def update(self, obs, actions, old_lp, old_v, v_last, rewards, done, hp):
        local, history, recent = obs
        values = self.norm.denormalize(old_v) if self.norm.debias > 0 else old_v
        last = self.norm.denormalize(v_last) if self.norm.debias > 0 else v_last
        adv, ret = M.compute_gae(rewards, done, np.asarray(values, np.float32)[..., None],
                                 np.asarray(last, np.float32)[..., None], hp["gamma"], hp["gae_lambda"])
        device = local.device
        returns = torch.as_tensor(ret.reshape(-1), device=device)
        update_value_scale(self.critic, self.opt_c, self.norm, returns)
        targets = torch.as_tensor(self.norm.normalize(returns.cpu().numpy()), device=device, dtype=torch.float32)
        old_norm = torch.as_tensor(self.norm.normalize(values.reshape(-1)), device=device, dtype=torch.float32)
        adv = torch.as_tensor(adv.reshape(-1), device=device)
        adv = (adv - adv.mean()) / (adv.std() + 1e-8)
        local, history, recent = local.flatten(0, 1), history.flatten(0, 1), recent.flatten()
        features = torch.cat((local, history, recent[:, None]), dim=-1)
        actions, old_lp = actions.flatten(), old_lp.flatten()
        self.actor.train()
        self.critic.train()
        for _ in range(hp["ppo_epochs"]):
            permutation = torch.randperm(len(adv), device=device, generator=self.rng)
            for ix in minibatches(permutation, hp["n_minibatch"]):
                distribution = torch.distributions.Categorical(
                    logits=self.actor(local[ix], history[ix], recent=recent[ix]))
                loss = M.clipped_policy_loss(distribution.log_prob(actions[ix]), old_lp[ix], adv[ix],
                                             distribution.entropy(), hp["clip"], hp["entropy_coef"])
                self.opt_a.zero_grad(set_to_none=True)
                loss.backward()
                nn.utils.clip_grad_norm_(self.actor.parameters(), hp["max_grad_norm"])
                self.opt_a.step()
                value = self.critic(features[ix])
                clipped = old_norm[ix] + (value - old_norm[ix]).clamp(-hp["clip"], hp["clip"])
                value_loss = torch.maximum(
                    F.huber_loss(value, targets[ix], delta=hp["huber_delta"], reduction="none"),
                    F.huber_loss(clipped, targets[ix], delta=hp["huber_delta"], reduction="none")).mean()
                self.opt_c.zero_grad(set_to_none=True)
                value_loss.backward()
                nn.utils.clip_grad_norm_(self.critic.parameters(), hp["max_grad_norm"])
                self.opt_c.step()


def train(encoder, design, *, seed, window, device, hp, steps, objective, identity,
          resume, stop_after_update=None):
    torch.manual_seed(seed)
    cfg, rules, training, validation, _, _ = design
    bank = EncoderCache(encoder, window, device)
    actors = Actors("gmu").to(device)
    for actor in actors:
        actor.configure_reliability(encoder)
    recent_fn = RecentError.from_actor(actors[0])
    learners = [LocalPPO(actor, device, hp, 1000 * seed + i + 1) for i, actor in enumerate(actors)]
    length, n_envs = hp["rollout_len"], hp["n_envs"]
    total, achieved = pilot.budget(steps, hp)
    evaluations = sorted({round(total * k / hp["n_evals"]) for k in range(1, hp["n_evals"] + 1)} - {0})
    if resume.exists():
        # This file is written locally for this cell. Completed artifacts use weights_only.
        with resume.open("rb") as stream:
            saved = pickle.load(stream)
        if saved["identity"] != identity:
            raise ValueError("Independent IPPO resume identity differs")
        first, curve, snapshots = saved["update"] + 1, saved["curve"], saved["snapshots"]
        actors.load_state_dict(saved["actors"])
        for learner, state in zip(learners, saved["learners"], strict=True):
            learner.restore(state)
        envs = saved["envs"]
        envs.bank = bank
        _set_rng_state(saved["rng"])
    else:
        pool = E.ReplayPool(training, seed=900_000 + seed, meta=E.scenario_metadata(cfg.goals))
        envs = LocalEpisodes(bank, recent_fn, cfg, rules, pilot.cells.MAX_STEPS,
                             [pool.next() for _ in range(n_envs)], pool=pool, objective=objective)
        first, curve, snapshots = 1, [], {}

    for update in range(first, total + 1):
        shape = (length, n_envs, E.N_AGENTS)
        buffers = tuple(np.empty(shape + suffix, np.float32)
                        for suffix in ((E.LOCAL_DIM,), (M.H_DIM,), ()))
        actions = torch.empty(shape, dtype=torch.long, device=device)
        log_probs = torch.empty(shape, device=device)
        values = np.empty(shape, np.float32)
        rewards, done = np.empty(shape[:2], np.float32), np.empty(shape[:2], np.float32)
        actors.eval()
        for learner in learners:
            learner.critic.eval()
        with torch.no_grad():
            for t in range(length + 1):
                current = tuple(torch.as_tensor(x, device=device) for x in (envs.local, envs.hcur, envs.rcur))
                last = []
                for i, learner in enumerate(learners):
                    local, history, recent = (x[:, i] for x in current)
                    value = learner.critic(torch.cat((local, history, recent[:, None]), dim=-1)).cpu().numpy()
                    if t == length:
                        last.append(value)
                        continue
                    values[t, :, i] = value
                    dist = torch.distributions.Categorical(logits=learner.actor(local, history, recent=recent))
                    sample = torch.multinomial(dist.probs, 1, generator=learner.rng).squeeze(-1)
                    actions[t, :, i], log_probs[t, :, i] = sample, dist.log_prob(sample)
                if t == length:
                    break
                buffers[0][t], buffers[1][t], buffers[2][t] = envs.local, envs.hcur, envs.rcur
                rewards[t], done[t], _ = envs.step(actions[t].cpu().numpy())
        for i, learner in enumerate(learners):
            own = tuple(torch.as_tensor(x[:, :, i], device=device) for x in buffers)
            learner.update(own, actions[:, :, i], log_probs[:, :, i], values[:, :, i],
                           last[i], rewards, done, hp)
        if update in evaluations:
            summary = pilot.summarise(evaluate(actors, bank, recent_fn, validation, cfg, pilot.cells.MAX_STEPS,
                                               rules, device, strict_feedback=True))
            curve.append(dict(update=update, **{f"val_{k}": v for k, v in summary.items()}))
            snapshots[update] = {k: v.detach().to(device="cpu", copy=True) for k, v in actors.state_dict().items()}
            resume.parent.mkdir(parents=True, exist_ok=True)
            temporary = resume.with_suffix(".tmp")
            with temporary.open("wb") as stream:
                pickle.dump(dict(identity=identity, update=update, curve=curve, snapshots=snapshots, envs=envs,
                                 actors=actors.state_dict(), learners=[x.save() for x in learners],
                                 rng=_rng_state(device)), stream, protocol=pickle.HIGHEST_PROTOCOL)
            temporary.replace(resume)
            print(f"  S6/s{seed} independent IPPO {update}/{total} E1={summary['E1']:.3f} "
                  f"P1={summary['P1']:.3f}", flush=True)
            if stop_after_update == update:
                raise Interrupted("Independent IPPO test interruption")
    return curve, snapshots, achieved
