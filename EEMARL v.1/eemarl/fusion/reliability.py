"""Validation-only estimate of next-technique set F1; never uses test targets.

Two factors, both declared 2026-12-08 before any production result (constants fixed, not tuned):

confidence factor  bin of the frozen head's confidence on the current history -> validation set F1 of that bin,
                   shrunk towards the pooled validation mean with pseudo-count SHRINK_K:
                   score_b = (sum_b + K * mean) / (n_b + K). A bin with NO validation window is unsupported and
                   gets 0 (state only). Shrinkage limits small-bin noise; it does not detect wrong history.
recent-error factor  set F1 of the encoder's predictions of the last RECENT_M commands ALREADY OBSERVED (command j
                   predicted from history [0, j)), smoothed towards the encoder's pooled validation F1 with
                   pseudo-count RECENT_K. Episode start: no command observed -> history is empty and the actor is
                   state only; one command observed -> no prediction can be scored yet -> the factor is the prior.
                   It reacts to past errors; it cannot foresee the next error.
The actor caps the history weight by confidence factor x recent-error factor ("recent-error-aware fallback").
"""
import numpy as np
import torch

N_BINS = 5
SET_THRESHOLD = 0.3
SHRINK_K = 10.0
RECENT_M = 3
RECENT_K = 1.0


def confidence(p):
    # Uncertainty of the most likely technique; do not let many easy negatives dominate.
    q = p.max(-1).values.clamp(1e-6, 1-1e-6)
    entropy = -(q*q.log() + (1-q)*(1-q).log()) / 0.6931471805599453
    return torch.where(q >= 0.3, 1-entropy, torch.zeros_like(q))


def _bins(p):
    return (confidence(p) * N_BINS).long().clamp(max=N_BINS - 1)


@torch.no_grad()
def _probs(model, x, mask, device):
    """Next-technique probabilities of the frozen head for windows (x, mask), on the CPU in float64."""
    out = []
    for start in range(0, len(x), 256):
        h = model.history(torch.as_tensor(x[start:start+256], device=device),
                          torch.as_tensor(mask[start:start+256], device=device))
        out.append(model.head(h).sigmoid().double().cpu())
    return torch.cat(out) if out else torch.zeros((0, 1), dtype=torch.float64)


def _set_f1(p, target):
    pred = p >= SET_THRESHOLD
    denom = pred.sum(-1) + target.sum(-1)
    return 2*(pred & target).sum(-1).double()/denom.clamp_min(1)


def bin_scores(bins, quality, k=SHRINK_K):
    """(shrunk scores, counts, standard errors) from per-window bins and set F1, float64 on the CPU."""
    bins, quality = torch.as_tensor(bins).long(), torch.as_tensor(quality, dtype=torch.float64)
    counts = torch.zeros(N_BINS, dtype=torch.float64).scatter_add_(0, bins, torch.ones_like(quality))
    totals = torch.zeros(N_BINS, dtype=torch.float64).scatter_add_(0, bins, quality)
    sq = torch.zeros(N_BINS, dtype=torch.float64).scatter_add_(0, bins, quality * quality)
    mean = float(totals.sum() / counts.sum()) if float(counts.sum()) > 0 else 0.0
    scores = torch.where(counts > 0, (totals + k * mean) / (counts + k), torch.zeros_like(totals))
    raw_mean = totals / counts.clamp_min(1)
    var = (sq / counts.clamp_min(1) - raw_mean ** 2).clamp_min(0)
    se = torch.where(counts > 1, (var / (counts - 1).clamp_min(1)).sqrt(), torch.full_like(var, float("nan")))
    return scores, counts, se


@torch.no_grad()
def calibrate(model, validation, device):
    """Bin scores = shrunk mean per-window set F1 of the validation windows in each confidence bin. Counting runs
    on the CPU in float64 (no GPU atomics), so the scores are identical on every run of one stack."""
    x, mask, y = validation[:3]
    p = _probs(model, x, mask, device)
    quality = _set_f1(p, torch.as_tensor(np.asarray(y)).bool())
    scores, counts, se = bin_scores(_bins(p), quality)
    model.reliability_scores = scores.float().to(device)
    model.reliability_counts = counts.long()
    model.reliability_se = se                    # raw-bin standard errors (not the shrunk score's uncertainty)
    model.reliability_prior = float(quality.mean()) if len(quality) else 0.0
    return model


def set_f1_np(p, target_ids):
    pred = p >= SET_THRESHOLD
    tgt = np.zeros(len(p), bool)
    tgt[list(target_ids)] = True
    return 2.0 * float((pred & tgt).sum()) / max(int(pred.sum() + tgt.sum()), 1)


class RecentError:
    """Recent-error factor of one encoder (picklable: numpy copies of the frozen head and the prior).

    `column(table, commands, horizon)[t]` uses only history rows j < t and commands j < t (both already observed
    at decision t). `table` may be another run's (borrowed) table: its row min(j, last) predicts THIS run's
    command j, as in the borrowed-history intervention."""

    def __init__(self, weight, bias, prior):
        self.W = np.asarray(weight, np.float64)
        self.b = np.asarray(bias, np.float64)
        self.prior = float(prior)

    @classmethod
    def from_actor(cls, actor):
        return cls(actor.reliability_weight.detach().cpu().numpy(), actor.reliability_bias.detach().cpu().numpy(),
                   float(actor.reliability_prior))

    def column(self, table, commands, horizon):
        n = int(horizon) + 1
        f1 = np.full(n, np.nan)
        if table is not None and len(table) > 1:
            last = len(table) - 1
            for j in range(1, min(len(commands), n)):
                z = np.asarray(table[min(j, last)], np.float64) @ self.W.T + self.b
                f1[j] = set_f1_np(1.0 / (1.0 + np.exp(-z)), commands[j])
        out = np.empty(n, np.float32)
        for t in range(n):
            seen = [f1[j] for j in range(max(1, t - RECENT_M), t) if np.isfinite(f1[j])]
            out[t] = (sum(seen) + RECENT_K * self.prior) / (len(seen) + RECENT_K)
        return out


def recent_windows(f1, owners, prior):
    """Encoder-level analogue for validation windows (consecutive windows of a run = consecutive commands):
    window i uses the F1 of the previous RECENT_M windows of the same run only."""
    f1 = np.asarray(f1, np.float64)
    out = np.empty(len(f1))
    for i in range(len(f1)):
        prev = [f1[j] for j in range(max(0, i - RECENT_M), i) if owners[j] == owners[i]]
        out[i] = (sum(prev) + RECENT_K * prior) / (len(prev) + RECENT_K)
    return out


def _corrupt(x, mask, kind, rng, donors=None):
    """Wrong histories for the same validation windows. Targets are NOT changed, so a wrong history should
    predict worse; the question is whether its reliability score also falls."""
    x, mask = np.array(x, copy=True), np.array(mask, copy=True)
    n = len(x)
    if kind == "order_shuffled":                       # same techniques, wrong order
        for i in range(n):
            idx = np.flatnonzero(mask[i] > 0)
            if len(idx) > 1:
                x[i, idx] = x[i, rng.permutation(idx)]
    elif kind == "other_run_history":                  # a training run's history: never this validation run
        dx, dm = donors
        pick = rng.integers(0, len(dx), n)
        x, mask = np.array(dx[pick], copy=True), np.array(dm[pick], copy=True)
    elif kind == "random_techniques":                  # each seen step replaced by one random technique
        seen = np.flatnonzero(x.reshape(-1, x.shape[-1]).sum(0) > 0)
        for i in range(n):
            for k in np.flatnonzero(mask[i] > 0):
                x[i, k] = 0.0
                x[i, k, rng.choice(seen)] = 1.0
    elif kind == "last_command_only":                  # history truncated to one command
        for i in range(n):
            idx = np.flatnonzero(mask[i] > 0)
            if len(idx) > 1:
                x[i, idx[:-1]] = 0.0
                mask[i, idx[:-1]] = 0.0
    else:
        raise ValueError(kind)
    return x, mask


CORRUPTIONS = ("order_shuffled", "other_run_history", "random_techniques", "last_command_only")


def _halves(owners, gap=0):
    """Two calibration parts per validation run: the first part (True) and the last part (False), with `gap`
    windows in the MIDDLE of the run left out of both (None), so that no window of one part shares history
    commands or a target with the other when gap >= the history window length. Centring the gap keeps both parts
    non-empty for runs of at least gap + 2 windows (a run of 27 windows with gap 16: 5 | 16 left out | 6)."""
    owners = list(owners)
    a = np.array([None] * len(owners), object)
    for o in sorted(set(owners)):
        idx = [i for i, w in enumerate(owners) if w == o]
        h = max(len(idx) - gap, 0) // 2
        for i in idx[:h]:
            a[i] = True
        for i in idx[h + gap:]:
            a[i] = False
    return a


@torch.no_grad()
def sensitivity(model, validation, device, seed=0, owners=None, donors=None, gap=16):
    """Validation-only diagnostic (descriptive, never a pass/fail rule and never used for selection).

    in_sample      bins fitted on these same windows: optimistic by construction (shrinkage keeps it close to, not
                   equal to, the mean F1); not calibration evidence
    cross_fitted   bins fitted on one contiguous half of each validation run, applied to the other half, with a
                   gap of `gap` windows (the history length) in the middle; None when the runs are too short.
                   Out of sample for the bin scores only: validation selected the checkpoint and the halves come
                   from the same attack run
    combined_*     confidence factor x recent-error factor (the actor's cap), recent errors from the previous
                   windows of the same run under the same history condition
    wrong history  four corruptions with unchanged targets; `other_run_history` takes donor windows from the
                   fold's TRAINING runs, so it is never the validation run itself. Reported per window: how often
                   reliability fell, and over-confidence = reliability minus actual set F1.
    """
    x, mask, y = validation[:3]
    target = torch.as_tensor(np.asarray(y)).bool()
    scores = model.reliability_scores.double().cpu()
    rng = np.random.default_rng(seed)

    def one(xc, mc):
        p = _probs(model, xc, mc, device)
        b = _bins(p)
        return scores[b], _set_f1(p, target), b

    own = list(owners) if owners is not None else ["run"] * len(x)
    base_rel, base_f1, base_bins = one(x, mask)
    prior = float(getattr(model, "reliability_prior", float(base_f1.mean()) if len(x) else 0.0))
    base_comb = base_rel * torch.as_tensor(recent_windows(base_f1.numpy(), own, prior))
    se = getattr(model, "reliability_se", None)
    out = {"n_windows": int(len(x)), "n_validation_runs": len(set(own)),
           "shrink_k": SHRINK_K, "recent_m": RECENT_M, "recent_k": RECENT_K, "prior_set_f1": prior,
           "bin_counts": [int(c) for c in model.reliability_counts],
           "bin_scores": [float(s) for s in scores],
           "bin_se_raw": [None if se is None or not np.isfinite(float(v)) else float(v) for v in
                          (se if se is not None else [None] * N_BINS)],
           "bin_se_note": "standard error of the raw bin mean F1 (None for bins with < 2 windows); not the "
                          "uncertainty of the shrunk score",
           "in_sample": {"mean_reliability": float(base_rel.mean()), "mean_set_f1": float(base_f1.mean()),
                         "over_confidence": float((base_rel - base_f1).mean()),
                         "mean_combined": float(base_comb.mean())},
           "cross_fitted": None}
    half = _halves(own, gap)
    fit_a, fit_b = (half == True), (half == False)                     # noqa: E712 (object array)
    if fit_a.any() and fit_b.any():
        oof = torch.full_like(base_rel, float("nan"))
        for fit, use in ((fit_a, fit_b), (fit_b, fit_a)):
            s, _, _ = bin_scores(base_bins[torch.as_tensor(fit)], base_f1[torch.as_tensor(fit)])
            oof[torch.as_tensor(use)] = s[base_bins[torch.as_tensor(use)]]
        ok = torch.isfinite(oof)
        o, f = oof[ok], base_f1[ok]
        out["cross_fitted"] = {"windows_used": int(ok.sum()), "gap": int(gap),
                               "mean_reliability": float(o.mean()), "mean_set_f1": float(f.mean()),
                               "over_confidence": float((o - f).mean()),
                               "mean_abs_error": float((o - f).abs().mean())}
        if len(o) > 2 and float(o.std()) > 0 and float(f.std()) > 0:
            out["cross_fitted"]["corr_reliability_f1"] = float(np.corrcoef(o.numpy(), f.numpy())[0, 1])
    for kind in CORRUPTIONS:
        if kind == "other_run_history" and (donors is None or len(donors[0]) == 0):
            out[kind] = None
            continue
        rel, f1, _ = one(*_corrupt(x, mask, kind, rng, donors))
        comb = rel * torch.as_tensor(recent_windows(f1.numpy(), own, prior))
        out[kind] = {"mean_reliability": float(rel.mean()), "mean_set_f1": float(f1.mean()),
                     "over_confidence": float((rel - f1).mean()),
                     "share_reliability_fell": float((rel < base_rel).double().mean()),
                     "share_f1_fell": float((f1 < base_f1).double().mean()),
                     "mean_combined": float(comb.mean()),
                     "over_confidence_combined": float((comb - f1).mean()),
                     "share_combined_fell": float((comb < base_comb).double().mean())}
    return out
