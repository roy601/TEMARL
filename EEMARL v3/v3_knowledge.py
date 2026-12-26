# -*- coding: utf-8 -*-
"""What a defender can know from its own decoy logs (EEMARL v3, Stage 0). DEPLOYABLE: past only, no simulator state.

BurnTracker: per attack stream, the posterior probability that the attacker has detected the deception (sim.py's
`burned`), by Bayes' rule from what the decoys log after each tick and from the declared world model:

  logged per command executed in a defended zone   the zone's agent, the EXECUTED response d, the command's techniques
                                                   (known once it has executed), engaged or not; plus which zones
                                                   executed a high response in that tick
  world model                                      engagement probability rho = efficacy * score(labels, d); exposure on
                                                   an engaged command beta * (1 - rho); an engaged lure with no other
                                                   zone executing high is a dead end with exposure dead_end_exposure

  engaged       the attack was not exposed before this command (an exposed attack never engages). After it:
                q = beta * (1 - rho), or 1 - (1 - q) * (1 - dead_end_exposure) for a dead-end lure.
  not engaged   b' = b / (b + (1 - b) * (1 - rho)): an exposed attack explains the miss with certainty.

  Not modelled (small): a lure that loses a partner to another lure (capacity block) is treated as handed off.
  Commands in undefended zones (Internet, Firewall) are not logged and cannot engage, so they change nothing.

scope 'shared'  one posterior per attack from every decoy's log (a deception console / SIEM; the default)
scope 'own'     one posterior per (honeypot, attack) from that honeypot's own log only

`READS` lists the info fields the tracker uses; test_v3.py checks that changing any other field (exposed, wired,
reward, chain, ...) changes nothing.
"""
from __future__ import annotations

import numpy as np

HIGH = frozenset((2, 5))
LURES = frozenset((3, 4))
READS = ("s", "ag", "d", "labels", "engaged")        # per stream record; plus info["executed"]
SCOPES = ("shared", "own")


class BurnTracker:
    def __init__(self, score, beta: float, efficacy: float, dead_end_exposure: float, scope: str = "shared"):
        if scope not in SCOPES:
            raise ValueError(f"scope must be one of {SCOPES}")
        for name, v in (("beta", beta), ("efficacy", efficacy), ("dead_end_exposure", dead_end_exposure)):
            if not 0.0 <= float(v) <= 1.0:
                raise ValueError(f"{name} must be a probability")
        self.score, self.beta, self.eff, self.q_dead = score, float(beta), float(efficacy), float(dead_end_exposure)
        self.scope = scope
        self.p = {}

    @classmethod
    def of(cls, env, cfg, scope="shared"):
        return cls(env.score, cfg.beta, cfg.efficacy, env.crules.dead_end_exposure, scope)

    def begin(self):
        self.p = {}

    def _k(self, key, agent):
        return key if self.scope == "shared" else (agent, key)

    def posterior(self, key, agent=None) -> float:
        """P(burned) of attack `key` (as seen by `agent` with scope 'own'); 0 before anything was logged."""
        if self.scope == "own" and agent is None:
            raise ValueError("scope 'own' needs the honeypot")
        return self.p.get(self._k(key, agent), 0.0)

    def update(self, info):
        """After one tick: info is sim.step's info (only READS and 'executed' are used)."""
        exe = [int(a) for a in info["executed"]]
        high = {i for i, a in enumerate(exe) if a in HIGH}
        for r in info["streams"]:
            ag = r["ag"]
            if ag is None:
                continue
            d = int(r["d"])
            rho = self.eff * float(self.score(tuple(r["labels"]), d))
            k = self._k(r["s"], ag)
            if r["engaged"]:
                q = self.beta * (1.0 - rho)
                if d in LURES and not (high - {ag}):
                    q = 1.0 - (1.0 - q) * (1.0 - self.q_dead)
                self.p[k] = q
            else:
                b = self.p.get(k, 0.0)
                den = b + (1.0 - b) * (1.0 - rho)
                self.p[k] = b / den if den > 0.0 else 1.0


class Calibration:
    """Reliability of a probability against a 0/1 truth (Brier score, the Brier score of the base rate, 10-bin ECE)."""

    def __init__(self, bins: int = 10):
        self.bins = int(bins)
        self.n = np.zeros(self.bins)
        self.sp = np.zeros(self.bins)
        self.sy = np.zeros(self.bins)
        self.sq = 0.0
        self.count = self.pos = 0

    def add(self, p: float, y: bool):
        p, y = float(p), float(bool(y))
        b = min(int(p * self.bins), self.bins - 1)
        self.n[b] += 1
        self.sp[b] += p
        self.sy[b] += y
        self.sq += (p - y) ** 2
        self.count += 1
        self.pos += y

    def summary(self):
        if not self.count:
            return {"n": 0}
        base = self.pos / self.count
        used = self.n > 0
        ece = float(np.sum(np.abs(self.sp[used] - self.sy[used])) / self.count)
        return {"n": int(self.count), "positive_rate": float(base), "brier": float(self.sq / self.count),
                "brier_base_rate": float(base * (1.0 - base)), "ece": ece,
                "bins": [{"lo": i / self.bins, "n": int(self.n[i]),
                          "mean_p": float(self.sp[i] / self.n[i]) if self.n[i] else None,
                          "rate": float(self.sy[i] / self.n[i]) if self.n[i] else None} for i in range(self.bins)]}
