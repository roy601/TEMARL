"""Closed-loop response controls; total simulator effects, no matched-timing claim."""
import numpy as np
class RandomResponse:
    def __init__(self): self.rng = {}
    def begin(self,k,env): self.rng[k] = np.random.default_rng([500000,k])
    def __call__(self,k,env,a): return self.rng[k].integers(0,6,4)
CONDITIONS = ("dynamic", "best_fixed", "random_response", "knockout_lure", "budget_off", "history_zero", "history_shuffled")
ESTIMANDS = {k: "Total closed-loop simulation effect: normal responses minus " + k for k in CONDITIONS}
