"""Compare saved concurrent defenders under matched local sighting dropout."""
import argparse

import numpy as np
import torch

import run_independent_pilot as prior
from adapter import A, L_NSEEN, L_SIGHTED, L_TECH
from common import E, HERE, S, cells, paths
from local_concurrent import Actors, LocalAdapter, actor_inputs, encoder_cache
from train_independent_concurrent import evaluate as clear_evaluate

ROOT = HERE / "fog_results"
LEVELS = (0, 20, 50, 90)
MASK_SEED = 912_041


class FogAdapter(LocalAdapter):
    def __init__(self, cfg, bank, fog):
        super().__init__(cfg, S.PRIMARY_RULES, bank)
        self.fog = fog / 100

    def reset(self, bundle):
        super().reset(bundle)
        fingerprint = paths.fingerprint(dict(seed=MASK_SEED, bundle=bundle.key))
        rng = np.random.default_rng(int(fingerprint[:16], 16))
        self.uniforms = rng.random((sum(s.horizon for s in bundle.specs), A))
        self.tick = self.opportunities = self.hidden = 0
        return self

    def step(self, actions):
        masked = np.flatnonzero(self.uniforms[self.tick] < self.fog)
        self.tick += 1
        saved = [(i, [window.copy() for window in self.windows[i]],
                  self.histories[i].copy(), self.stored[i].copy()) for i in masked]
        result = super().step(actions)
        sighted = self.visible.any(axis=1)
        self.opportunities += int(sighted.sum())
        self.hidden += int(sighted[masked].sum())
        for i, windows, history, stored in saved:
            self.windows[i] = windows
            self.histories[i], self.stored[i] = history, stored
            self.visible[i] = 0
            self.local[i, L_SIGHTED] = self.local[i, L_NSEEN] = 0
            self.local[i, L_TECH:L_TECH + E.NT] = 0
        return result


@torch.no_grad()
def replay(actor, bank, cfg, bundles, device, fog):
    actor.eval()
    rows, counts = [], []
    for start in range(0, len(bundles), 64):
        envs = [FogAdapter(cfg, bank, fog).reset(b) for b in bundles[start:start + 64]]
        active = envs
        while active:
            actions = actor(actor_inputs(active, device)).argmax(-1).cpu().numpy()
            for env, action in zip(active, actions, strict=True):
                env.step(action)
            active = [env for env in active if not env.done]
        rows.extend(env.row() for env in envs)
        counts.extend((env.hidden, env.opportunities) for env in envs)
    if [{k: r[k] for k in b.key} for r, b in zip(rows, bundles, strict=True)] != [b.key for b in bundles]:
        raise ValueError("Replay changed bundle identities or order")
    return rows, counts


def evaluate_cell(fold, seed, learner, device, *, smoke=False, same_stack=False):
    split = prior.C.pilot_fold(fold)
    cfg, _ = cells.config()
    bundles = prior.B.validation_bundles(split, seed, 10, prior.B.FINAL_SEED, cfg, max_offset=0)
    dest = prior.cell_dir(prior.ROOT, fold, seed, learner)
    source = paths.read_json(dest / "result.json")
    if (source["fold"], source["seed"], source["learner"]) != (fold, seed, learner):
        raise ValueError("Saved learner or fold metadata differs")
    identity = source["identity"]
    if same_stack:
        _, _, base = prior.design(fold, seed, device, prior.TR.BUDGET, prior.TR.HP, 10)
        identity = paths.fingerprint(dict(base=base, learner=learner))
    prior.check(dest, identity, bundles, prior.TR.BUDGET)
    model, _ = prior.encoders.load_encoder(fold, seed, device)
    actor = Actors(learner == "Independent IPPO", model).to(device)
    actor.load_state_dict(torch.load(dest / "actor.pt", map_location="cpu", weights_only=True), strict=True)
    bank = encoder_cache(model, device)
    if smoke:
        bundles = bundles[:3]
        env = FogAdapter(cfg, bank, 100).reset(bundles[0])
        env.step(np.zeros(A, dtype=np.int64))
        if env.visible.any() or env.stored.any() or env.histories.any() or env.hidden != env.opportunities:
            raise ValueError("A fully hidden sighting leaked into the current or historical observation")
    levels = {}
    for fog in LEVELS:
        rows, counts = replay(actor, bank, cfg, bundles, device, fog)
        if fog == 0:
            expected = (clear_evaluate(actor, bank, cfg, S.PRIMARY_RULES, bundles, device)
                        if smoke or not same_stack else prior.C.read_rows(dest / "rows.json.gz"))
            if rows != expected or any(hidden for hidden, _ in counts):
                raise ValueError("Clear replay differs from the unfogged reference")
        hidden, opportunities = map(sum, zip(*counts, strict=True))
        levels[str(fog)] = dict(metrics=prior.summarise(rows), hidden=hidden, opportunities=opportunities,
                                bundles=[dict(row=row, hidden=h, opportunities=n)
                                         for row, (h, n) in zip(rows, counts, strict=True)])
    return dict(fold=fold, seed=seed, learner=learner, actor_sha256=source["files"]["actor.pt"], levels=levels)


def report(results):
    lines = ["# Concurrent defender fog replay", "",
             "Frozen S2/S3 actors, K=1, same original evaluation draws. Fog independently hides new "
             "sightings per agent-tick. Previous visible history and own response feedback remain available.", "",
             "| Fold | Fog | Learner | E1 | P1 | Depth | Joint protection | Cost per bundle | Observed dropout |",
             "| --- | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: |"]
    for scope in (*prior.FOLDS, "Overall"):
        for fog in LEVELS:
            for learner in prior.LEARNERS:
                group = [r["levels"][str(fog)] for r in results if r["learner"] == learner
                         and scope in (r["fold"], "Overall")]
                e1, p1, depth, joint, cost = (np.mean([r["metrics"][key]["value"] for r in group])
                                             for key in prior.METRICS[:5])
                total = sum(r["opportunities"] for r in group)
                hidden = sum(r["hidden"] for r in group)
                rate = f"{hidden / total:.1%}" if total else "N/A"
                lines.append(f"| {scope} | {fog}% | {learner} | {e1:.3f} | {p1:.2%} | {depth:.3f} | "
                             f"{joint:.2%} | {cost:.3f} | {rate} |")
    lines += ["", "Means weight cells equally. Observed dropout counts agent-ticks with at least one "
              "sighting. Common masks are nested across fog levels. Actual local opportunities may change "
              "as policies produce different trajectories.", ""]
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("smoke", "run"))
    parser.add_argument("--device", choices=("cpu", "cuda"), default="cuda")
    args = parser.parse_args()
    prior.DEV.configure(args.device, 1)
    prior.DEV.preflight(args.device)
    stack = prior.encoders.stack_of(args.device)
    same_stack = stack == paths.read_json(prior.ROOT / "STACK.json")
    cohort = prior.cohort()
    if args.stage == "smoke":
        for item in cohort[:2]:
            evaluate_cell(*item, args.device, smoke=True, same_stack=same_stack)
        print("Fog smoke passed for both learners and all four levels.", flush=True)
        return 0
    with prior.single_writer(ROOT / "run.lock"):
        results = []
        for item in cohort:
            results.append(evaluate_cell(*item, args.device, same_stack=same_stack))
            print(f"{len(results)}/{len(cohort)} complete: {' / '.join(map(str, item))}", flush=True)
        prior.C.write_rows(ROOT / "RESULTS.json.gz", dict(stack=stack, same_source_stack=same_stack,
                                                         mask_seed=MASK_SEED, cells=results))
        paths.write_bytes(ROOT / "SUMMARY.md", report(results).encode("utf-8"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
