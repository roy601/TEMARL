"""Fixed-honeypot response assumptions; no empirical response probabilities are claimed."""
from dataclasses import dataclass, asdict, replace
ACTIONS = ("ordinary", "banner", "sandbox", "credential_lure", "file_lure", "paced_output")
HIGH_TYPES = ("sandbox", "paced_output")
LOW_TYPES = ("banner", "credential_lure", "file_lure")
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
