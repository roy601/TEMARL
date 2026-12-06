"""Fixed-honeypot response assumptions; no empirical response probabilities are claimed.

The five special responses are ABSTRACT response classes. Each one inherits exactly one D1.0 decoy payoff
column (INHERITED_COLUMN, checked at import by env.py) plus a declared cost class and lure role. No class
simulates a concrete behaviour such as a banner change, a generated filesystem or output pacing; the names
therefore state only cost class, lure role and inherited column (correction prompt Section 1: do not rename
the old decoy types as if they had new effects).
"""
from dataclasses import dataclass, asdict, replace
ACTIONS = ("ordinary", "low_network", "high_environment", "lure_credential", "lure_file", "high_persona")
INHERITED_COLUMN = {"ordinary": "null_response", "low_network": "decoy_network_resource",
                    "high_environment": "decoy_environment", "lure_credential": "decoy_credential",
                    "lure_file": "decoy_file", "high_persona": "decoy_persona"}
HIGH_TYPES = ("high_environment", "high_persona")          # count against K; may receive a lure handoff
LOW_TYPES = ("low_network", "lure_credential", "lure_file")
LURE_TYPES = ("lure_credential", "lure_file")              # a successful engagement may initiate a handoff
@dataclass(frozen=True)
class Rules:
    name: str = "response_v2"
    capacity: str = "hard"
    lure_redirect: bool = True
    dead_end_exposure: float = 0.4
    chain_bonus: float = 1.0
    cost_high: float = 0.5
    cost_low: float = 0.1
    ordinary_efficacy: float = 0.05
    def __post_init__(self):
        if self.capacity not in ("hard", "unlimited"): raise ValueError("invalid response budget")
        if not 0 <= self.dead_end_exposure <= 1 or not 0 <= self.ordinary_efficacy <= 1: raise ValueError("invalid probability")
        if min(self.cost_high,self.cost_low,self.chain_bonus)<0: raise ValueError("negative cost")
    def to_dict(self): return asdict(self)
PRIMARY = Rules()
HARD_CAPACITY = PRIMARY
PRESETS = {PRIMARY.name: PRIMARY, "budget_off": replace(PRIMARY, capacity="unlimited")}
