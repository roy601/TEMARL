"""Defender-only mission overlay on the existing recorded-stream simulator."""
from dataclasses import dataclass
from math import isfinite

from sim import ConcurrentEnv, E, PRIMARY_RULES

ZONES = tuple(E.POSITIONS[i] for i in E.AGENT_ZONE)


@dataclass(frozen=True)
class LinkCase:
    """Synthetic event. Local facts arrive a tick before the containment vote."""

    alert_tick: int
    source: str
    destination: str
    incident: bool
    service_in_use: bool


@dataclass(frozen=True)
class Action:
    response: int = 0
    vote: bool = False
    send: bool = False


class MissionEnv:
    """One defensive vote and at most one bit per zone per active link case.

    An active case is visible only to its two endpoints. The source gets its
    synthetic incident alert and the destination gets its service demand.
    Votes close the simulated link only when both endpoints approve.
    """

    def __init__(self, cfg, *, missed_cost=2.0, outage_cost=3.0, rules=PRIMARY_RULES):
        if any(not isfinite(x) or x < 0 for x in (missed_cost, outage_cost)):
            raise ValueError("Mission penalties must be finite and nonnegative")
        self.replay = ConcurrentEnv(cfg, rules)
        self.missed_cost, self.outage_cost = missed_cost, outage_cost

    def reset(self, specs, offsets, cases=()):
        cases = tuple(sorted(cases, key=lambda c: c.alert_tick))
        for case in cases:
            if (type(case.alert_tick) is not int or case.alert_tick < 0
                    or case.source not in ZONES or case.destination not in ZONES
                    or case.source == case.destination or type(case.incident) is not bool
                    or type(case.service_in_use) is not bool):
                raise ValueError("Invalid synthetic link case")
        if any(a.alert_tick + 1 >= b.alert_tick for a, b in zip(cases, cases[1:])):
            raise ValueError("Link cases must not overlap")
        self.replay.reset(specs, offsets)
        self.cases = {tick: case for case in cases for tick in (case.alert_tick, case.alert_tick + 1)}
        self.messages = {}
        self.results = []
        self.seen = [[] for _ in ZONES]
        return self.observe()

    def observe(self):
        """Return one local observation per existing zone, in simulator order."""
        tick = self.replay.T
        case = self.cases.get(tick) if not self.replay.done else None
        if case and tick != case.alert_tick and (tick, case.source) not in self.messages:
            case = None
        out = []
        for zone, seen in zip(ZONES, self.seen, strict=True):
            link = None
            if case is not None and zone in (case.source, case.destination):
                source = zone == case.source
                phase = "alert" if tick == case.alert_tick else "vote"
                link = dict(peer=case.destination if source else case.source, phase=phase,
                            incident=case.incident if source else None,
                            service_in_use=case.service_in_use if not source else None,
                            message=self.messages.get((tick, zone)) if phase == "vote" else None)
            out.append(dict(zone=zone, seen=tuple(seen), link=link))
        return tuple(out)

    def step(self, actions):
        if self.replay.done:
            raise RuntimeError("Episode already finished")
        actions = tuple(actions)
        if len(actions) != len(ZONES) or any(not isinstance(a, Action) or
                                             type(a.vote) is not bool or type(a.send) is not bool
                                             for a in actions):
            raise ValueError("Provide one defensive action per existing zone")
        tick = self.replay.T
        case = self.cases.get(tick)
        reward, done, replay_info = self.replay.step([a.response for a in actions])
        self.seen = [[] for _ in ZONES]
        for event in replay_info["streams"]:
            if event["ag"] is not None:
                self.seen[event["ag"]].append(tuple(event["labels"]))
        mission = None
        if case is not None:
            delivered = (tick, case.source) in self.messages
            self.messages.pop((tick, case.source), None)
            self.messages.pop((tick, case.destination), None)
            source, dest = (actions[ZONES.index(z)] for z in (case.source, case.destination))
            if tick == case.alert_tick and not done and self.replay.T == tick + 1:
                self.messages[tick + 1, case.destination] = source.send
                self.messages[tick + 1, case.source] = dest.send
            if tick == case.alert_tick + 1 and delivered:
                closed = source.vote and dest.vote
                missed = case.incident and not closed
                outage = case.service_in_use and closed
                mission = dict(tick=tick, incident=case.incident, contained=case.incident and closed,
                               missed=missed, outage=outage, closed=closed,
                               unilateral=source.vote != dest.vote,
                               penalty=self.missed_cost * missed + self.outage_cost * outage)
                self.results.append(mission)
                reward -= mission["penalty"]
        return self.observe(), reward, done, {"replay": replay_info, "mission": mission}

    def summary(self):
        """Keep the synthetic mission metrics separate from recorded-stream outcomes."""
        counts = {key: sum(row[key] for row in self.results)
                  for key in ("incident", "contained", "missed", "outage", "closed", "unilateral", "penalty")}
        return dict(cases_resolved=len(self.results), cases_unresolved=len(self.cases) // 2 - len(self.results),
                    mission=counts, streams=self.replay.stream_stats())
