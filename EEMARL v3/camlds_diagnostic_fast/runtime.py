"""Bounded, deterministic memoization only. Original scientific source identity stays intact."""
from collections import OrderedDict
from pathlib import Path
import sys
import numpy as np
import torch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'camlds_diagnostic'))
import common as Q
from world import Bank

ORIGINAL_FEATURES = Bank.features
ORIGINAL_BATCHES = Q.C.registry.T._batches
INSTALLED = False


class ResidentBatches:
    """Keep immutable encoder arrays on CUDA, avoiding three host transfers per update.

    Each process has at most 64 MiB of cached arrays. Strong references prevent reused
    ndarray ids from aliasing another dataset. Shapes/dtypes/order of each batch match.
    CPU and oversized arrays use the original path.
    """
    def __init__(self, limit=64 * 1024 * 1024):
        self.limit = limit
        self.entries = OrderedDict()
        self.bytes = 0
        self.hits = self.misses = 0

    def __call__(self, X, M, Y, idx, device):
        device = torch.device(device)
        size = sum(a.nbytes for a in (X, M, Y))
        if device.type != 'cuda' or size > self.limit:
            return ORIGINAL_BATCHES(X, M, Y, idx, device)
        key = (id(X), id(M), id(Y), str(device))
        if key not in self.entries:
            while self.entries and self.bytes + size > self.limit:
                _, (_, _, previous_size) = self.entries.popitem(last=False)
                self.bytes -= previous_size
            tensors = tuple(torch.from_numpy(a).to(device) for a in (X, M, Y))
            self.entries[key] = ((X, M, Y), tensors, size)
            self.bytes += size
            self.misses += 1
        else:
            self.hits += 1
        self.entries.move_to_end(key)
        tensors = self.entries[key][1]
        if isinstance(idx, slice):
            return tuple(t[idx].contiguous() for t in tensors)
        ix = torch.as_tensor(np.asarray(idx), dtype=torch.long, device=device)
        return tuple(torch.index_select(t, 0, ix) for t in tensors)


def cached_features(self, logs):
    # Preserve insertion order: averaging order can change floating point results.
    key = tuple((name, tuple(tuple(labels) for labels in seq)) for name, seq in logs.items())
    if not hasattr(self, '_fast_features'):
        self._fast_features = OrderedDict()
        self._fast_hits = self._fast_misses = 0
    cache = self._fast_features
    if key not in cache:
        h, recent = ORIGINAL_FEATURES(self, logs)
        cache[key] = (h.copy(), recent)
        self._fast_misses += 1
        if len(cache) > 2048:
            cache.popitem(last=False)
    else:
        self._fast_hits += 1
    cache.move_to_end(key)
    h, recent = cache[key]
    return h.copy(), recent


def install():
    global INSTALLED
    # A fresh verification worker does not call train_cell's setup. Match the
    # saved training stack BEFORE computing cell identity or running inference.
    Q.C.setup()
    if not INSTALLED:
        Q.C.registry.T._batches = ResidentBatches()
        Bank.features = cached_features
        INSTALLED = True
