"""Curriculum for the training environments only (EEMARL v2 pilot, 2026-12-18).

The frozen v.1 trainer (`eemarl.marl.trainer.train`) builds its vectorised environment by calling
`trainer.VecEnv(...)`. `pilot.py` points that name to `factory(spec)` for one cell and restores it afterwards.
No v.1 file is edited.

At the start of PPO update u (1-based), a factor c(u) = min(1, (u - 1) / (ramp * n_updates)) multiplies:
  - the response costs (a reward term), if spec["cost"];
  - the dead-end exposure probability (an environment rule, not a reward), if spec["exposure"].
With ramp = 0.5 the factor rises from 0 to 1 over the first half of the updates and stays at 1 afterwards.
Evaluation never uses this class: `evaluate` builds fresh environments with the original rules.
"""
from dataclasses import replace

from eemarl.marl import trainer

CONDITIONS = {
    "neither": {"cost": False, "exposure": False},
    "cost": {"cost": True, "exposure": False},
    "exposure": {"cost": False, "exposure": True},
    "both": {"cost": True, "exposure": True},
}
RAMP = 0.5


def factor(update, n_updates, ramp=RAMP):
    return min(1.0, (update - 1) / (ramp * n_updates))


class CurriculumVecEnv(trainer.VecEnv):
    def __init__(self, n, cfg, rules, episodes, max_steps, recent_fn=None, *, spec):
        super().__init__(n, cfg, rules, episodes, max_steps, recent_fn)
        self.spec = dict(spec)                      # cost, exposure, ramp, n_updates, rollout_len
        self.steps_taken = 0
        self.base_costs = self.envs[0].costs.copy()
        self.base_rules = rules
        self.current_factor = None
        self._apply(1)

    def _apply(self, update):
        c = factor(update, self.spec["n_updates"], self.spec["ramp"])
        cost_c = c if self.spec["cost"] else 1.0
        exp_c = c if self.spec["exposure"] else 1.0
        rules = replace(self.base_rules, dead_end_exposure=self.base_rules.dead_end_exposure * exp_c)
        for e in self.envs:
            e.costs = self.base_costs * cost_c
            e.rules = rules
        self.current_factor = (cost_c, exp_c)

    def step(self, actions):
        T = self.spec["rollout_len"]
        if self.steps_taken % T == 0:
            self._apply(self.steps_taken // T + 1)
        self.steps_taken += 1
        return super().step(actions)


class factory:
    """Callable with the signature of trainer.VecEnv; picklable (no lambda)."""

    def __init__(self, spec):
        self.spec = dict(spec)

    def __call__(self, n, cfg, rules, episodes, max_steps, recent_fn=None):
        return CurriculumVecEnv(n, cfg, rules, episodes, max_steps, recent_fn, spec=self.spec)
