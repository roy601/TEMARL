"""Training-only goal-loss reward adapter; frozen world and evaluation reward are untouched."""
from contextlib import contextmanager
from pathlib import Path
import sys
import math
import numpy as np
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'critic_pilot'))
import critic_inputs as CI
EP, C = CI.EP, CI.C
CONDITIONS = {'control': 0.0, 'goal_loss': 5.0}
_FILES = (Path(__file__), HERE / 'run_goal_loss.py', HERE / 'PROTOCOL.json')
_LOADED = {p.name: C.paths.sha_lf(p) for p in _FILES}
_BASE_IDENTITY, _BASE_TRAIN = EP.T.run_identity, EP.T.train
_CONTEXT = None


def code_identity():
    if {p.name: C.paths.sha_lf(p) for p in _FILES} != _LOADED:
        raise RuntimeError('Goal-loss pilot source/protocol changed during execution. Restart.')
    return {'goal_loss': _LOADED, 'critic': CI.code_identity()}


def _register(adapter):
    if _CONTEXT is not None:
        if adapter.penalty != _CONTEXT['penalty']:
            raise RuntimeError('Resume adapter belongs to another goal-loss condition')
        _CONTEXT['adapters'].append(adapter)


class GoalLossAdapter(CI.LocalGlobalAdapter):
    def __init__(self, *args, **kw):
        if _CONTEXT is None:
            raise RuntimeError('GoalLossAdapter is training-only and requires a condition binding')
        super().__init__(*args, **kw)
        self.penalty = _CONTEXT['penalty']
        self.lifetime_events = self.lifetime_ticks = 0
        self.lifetime_penalty = self.lifetime_base_reward = self.lifetime_shaped_reward = 0.0
        self.lifetime_ppo_reward = 0.0
        _register(self)

    def __setstate__(self, state):
        self.__dict__.update(state)
        _register(self)

    def reset(self, *args, **kw):
        self.penalised = set()
        return super().reset(*args, **kw)

    def step(self, actions):
        before = [s.objective for s in self.env.streams]
        reward, done, info, n = super().step(actions)
        lost = [i for i, s in enumerate(self.env.streams)
                if s.spec.p1 and not before[i] and s.objective and i not in self.penalised]
        self.penalised.update(lost)
        deduction = self.penalty * len(lost)
        shaped = reward if self.penalty == 0 else reward - deduction
        self.lifetime_events += len(lost)
        self.lifetime_ticks += 1
        self.lifetime_penalty += deduction
        self.lifetime_base_reward += reward
        self.lifetime_shaped_reward += shaped
        self.lifetime_ppo_reward += float(np.float32(shaped))
        return shaped, done, info, n

    def ledger(self):
        return {'ticks': self.lifetime_ticks, 'goal_losses': self.lifetime_events,
                'lambda': self.penalty, 'penalty': self.lifetime_penalty,
                'base_reward': self.lifetime_base_reward, 'shaped_reward': self.lifetime_shaped_reward,
                'ppo_reward': self.lifetime_ppo_reward}


def validate_ledger(rows, condition, expected_ticks=None, expected_envs=None):
    if condition not in CONDITIONS or not isinstance(rows, list) or not rows:
        return 'missing goal-loss ledger'
    if expected_envs is not None and len(rows) != expected_envs:
        return 'wrong number of training environments in ledger'
    for r in rows:
        if (not isinstance(r, dict) or set(r) != {'ticks','goal_losses','lambda','penalty','base_reward','shaped_reward','ppo_reward'}
                or any(not isinstance(r[k], int) or isinstance(r[k], bool) or r[k] < 0 for k in ('ticks','goal_losses'))
                or r['goal_losses'] > 2*r['ticks']):
            return 'malformed goal-loss event counters'
        if any(not isinstance(r[k], (int,float)) or not math.isfinite(r[k])
               for k in ('lambda','penalty','base_reward','shaped_reward','ppo_reward')):
            return 'invalid goal-loss reward totals'
        if (r['lambda'] != CONDITIONS[condition] or r['penalty'] != r['lambda']*r['goal_losses']
                or not math.isclose(r['shaped_reward'], r['base_reward']-r['penalty'], rel_tol=1e-8, abs_tol=1e-6)):
            return 'goal-loss penalty accounting differs'
    if expected_ticks is not None and sum(r['ticks'] for r in rows) != expected_ticks:
        return 'incomplete training ledger ticks'
    return None


def validate_ppo_reward(ledger, diagnostics):
    # Existing diagnostics sum each team reward once for each of the four agents.
    observed = sum(sum(d['team_reward_sum_by_proposal']) for d in diagnostics) / C.E.N_AGENTS
    expected = sum(r['ppo_reward'] for r in ledger)
    if not math.isfinite(observed) or not math.isclose(observed, expected, rel_tol=1e-10, abs_tol=1e-6):
        return 'goal ledger differs from the actual PPO rollout rewards'
    return None


@contextmanager
def binding(condition, capture=None):
    global _CONTEXT
    if condition not in CONDITIONS:
        raise ValueError('Unknown goal-loss condition')
    previous = (EP.T.Adapter, EP.T.critic_dim, EP.T.run_identity, EP.T.train, _CONTEXT)
    _CONTEXT = {'penalty': CONDITIONS[condition], 'adapters': []}
    def identity(*args, **kw):
        return C.paths.fingerprint({'base': _BASE_IDENTITY(*args, **kw), 'goal_loss': condition,
                                   'lambda': CONDITIONS[condition], 'source': code_identity(),
                                   'critic': 'local+global for MAPPO, original local for IPPO'})
    def train(*args, **kw):
        res = _BASE_TRAIN(*args, **kw)
        ledger = [a.ledger() for a in _CONTEXT['adapters']]
        why = validate_ledger(ledger, condition, expected_ticks=res['ticks'])
        why = why or validate_ppo_reward(ledger, res['diagnostics'])
        if why:
            raise RuntimeError(why)
        res['goal_loss_ledger'] = ledger
        if capture is not None:
            capture.update(res)
        return res
    EP.T.Adapter, EP.T.critic_dim = GoalLossAdapter, CI.critic_dim
    EP.T.run_identity, EP.T.train = identity, train
    try:
        yield
    finally:
        EP.T.Adapter, EP.T.critic_dim, EP.T.run_identity, EP.T.train, _CONTEXT = previous
