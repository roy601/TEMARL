# -*- coding: utf-8 -*-
"""The eight requested arms (no aliases) and the diagnostic arm. Every arm is a distinct
(encoder, learner, fusion) triple; tests/test_arms.py checks uniqueness and the runtime identity."""
from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Optional


@dataclass(frozen=True)
class Arm:
    name: str
    encoder: Optional[str]        # protocol 1.2 variant name, None = NoHistory
    learner: str                  # "MAPPO" (centralised critic) or "IPPO" (local critic)
    fusion: str                   # "gmu", "gmu_no_history" or "concat"
    role: str                     # "main" or "diagnostic"
    label: str

    @property
    def centralised(self) -> bool:
        return self.learner == "MAPPO"

    def to_dict(self):
        return asdict(self)


MAIN = (
    Arm("allpos_MAPPO", "allpos", "MAPPO", "gmu", "main", "Transformer allpos + MAPPO (TEMARL)"),
    Arm("allpos_IPPO", "allpos", "IPPO", "gmu", "main", "Transformer allpos + IPPO"),
    Arm("lstm_MAPPO", "lstm_allpos", "MAPPO", "gmu", "main", "LSTM + MAPPO"),
    Arm("lstm_IPPO", "lstm_allpos", "IPPO", "gmu", "main", "LSTM + IPPO"),
    Arm("gru_MAPPO", "gru_allpos", "MAPPO", "gmu", "main", "GRU + MAPPO"),
    Arm("gru_IPPO", "gru_allpos", "IPPO", "gmu", "main", "GRU + IPPO"),
    Arm("NoHistory_MAPPO", None, "MAPPO", "gmu_no_history", "main", "NoHistory + MAPPO"),
    Arm("NoHistory_IPPO", None, "IPPO", "gmu_no_history", "main", "NoHistory + IPPO"),
)
DIAGNOSTIC = (
    Arm("allpos_concat_MAPPO", "allpos", "MAPPO", "concat", "diagnostic",
        "Transformer allpos + MAPPO, concatenation instead of the gate (diagnostic)"),
)
ARMS = {a.name: a for a in MAIN + DIAGNOSTIC}
ENCODERS = ("allpos", "lstm_allpos", "gru_allpos")
TEMARL = "allpos_MAPPO"


def get(name: str) -> Arm:
    if name not in ARMS:
        raise KeyError(f"unknown arm {name!r}; arms: {sorted(ARMS)}")
    return ARMS[name]
