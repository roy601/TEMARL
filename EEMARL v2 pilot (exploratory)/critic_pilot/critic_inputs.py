"""Add local actor feedback to the central critic without editing pinned source files."""
from contextlib import contextmanager
from pathlib import Path
import sys
import numpy as np
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'exploration_pilot'))
import run_exploration as EP
import adapter as AD
import common as C

MODES = ('local_global', 'padded_control')
BASE_DIM = AD.critic_dim(True)
EXTRA_DIM = AD.LOCAL2_DIM - AD.A + 2 * C.N_SLOTS
FULL_DIM = BASE_DIM + EXTRA_DIM
_FILES = (Path(__file__), HERE / 'run_critic.py', HERE / 'PROTOCOL.json')
_LOADED = {p.name: C.paths.sha_lf(p) for p in _FILES}
_BASE_IDENTITY = EP.T.run_identity
_BASE_TRAIN = EP.T.train


def code_identity():
    if {p.name: C.paths.sha_lf(p) for p in _FILES} != _LOADED:
        raise RuntimeError('Critic pilot source/protocol changed during execution. Restart.')
    return {'critic': _LOADED, 'exploration': EP.T.exploration_identity(), 'base': C.code_identity()}


class LocalGlobalAdapter(AD.Adapter):
    padding_only = False

    def critic_input(self, centralised):
        base = super().critic_input(centralised)
        if not centralised:
            return base
        # The original central critic already has the agent one-hot in its last A columns.
        extra = np.concatenate([self.local[:, AD.A:], np.repeat(self.mask[None], AD.A, 0), self.sighted], 1)
        if self.padding_only:
            extra = np.zeros_like(extra)
        return np.concatenate([base, extra], 1)


class PaddedAdapter(LocalGlobalAdapter):
    padding_only = True


def critic_dim(centralised):
    return FULL_DIM if centralised else AD.critic_dim(False)


@contextmanager
def binding(mode, capture=None):
    """Per-process sequential binding; pool workers never run two cells concurrently inside one process."""
    if mode not in MODES:
        raise ValueError('Unknown critic mode')
    previous = (EP.T.Adapter, EP.T.critic_dim, EP.T.run_identity, EP.T.train)
    def identity(*args, **kw):
        return C.paths.fingerprint({'original': _BASE_IDENTITY(*args, **kw),
                                   'critic_mode': mode, 'source': code_identity(), 'width': FULL_DIM})
    def train(*args, **kw):
        res = _BASE_TRAIN(*args, **kw)
        if capture is not None:
            capture.update(res)
        return res
    EP.T.Adapter = LocalGlobalAdapter if mode == 'local_global' else PaddedAdapter
    EP.T.critic_dim = critic_dim
    EP.T.run_identity = identity
    EP.T.train = train
    try:
        yield
    finally:
        EP.T.Adapter, EP.T.critic_dim, EP.T.run_identity, EP.T.train = previous
