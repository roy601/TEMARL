"""Validation-only estimate of next-technique set F1; never uses test targets.

Bin scores are shrunk towards the pooled validation mean with a fixed pseudo-count (SHRINK_K windows, declared
2026-12-08 before any production result, not tuned): score_b = (sum_b + K * mean) / (n_b + K). One window can
therefore no longer set a bin to 1.0, and an empty bin receives the pooled mean.
"""
import numpy as np
import torch

N_BINS = 5
SET_THRESHOLD = 0.3
SHRINK_K = 10.0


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
    scores = (totals + k * mean) / (counts + k)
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
    model.reliability_se = se
    return model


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


def _halves(owners):
    """Two calibration halves: the first and second contiguous half of every validation run's windows."""
    owners = list(owners)
    a = np.zeros(len(owners), bool)
    for o in sorted(set(owners)):
        idx = [i for i, w in enumerate(owners) if w == o]
        a[idx[:len(idx) // 2]] = True
    return a


@torch.no_grad()
def sensitivity(model, validation, device, seed=0, owners=None, donors=None):
    """Validation-only diagnostic (descriptive, never a pass/fail rule and never used for selection).

    in_sample      reliability from bins fitted on these same windows (mean reliability = mean F1 by construction)
    cross_fitted   bins fitted on one contiguous half of each validation run, applied to the other half (out of
                   sample for the bin scores; validation still selected the checkpoint, and with one validation
                   run per fold the halves are not independent attacks)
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

    base_rel, base_f1, base_bins = one(x, mask)
    out = {"n_windows": int(len(x)), "n_validation_runs": len(set(owners)) if owners is not None else None,
           "shrink_k": SHRINK_K, "bin_counts": [int(c) for c in model.reliability_counts],
           "bin_scores": [float(s) for s in scores],
           "in_sample": {"mean_reliability": float(base_rel.mean()), "mean_set_f1": float(base_f1.mean()),
                         "over_confidence": float((base_rel - base_f1).mean())}}
    if owners is not None and len(x) >= 4:
        half = torch.as_tensor(_halves(owners))
        oof = torch.empty_like(base_rel)
        for side in (True, False):
            fit, use = half == side, half != side
            s, _, _ = bin_scores(base_bins[fit], base_f1[fit])
            oof[use] = s[base_bins[use]]
        out["cross_fitted"] = {"mean_reliability": float(oof.mean()), "mean_set_f1": float(base_f1.mean()),
                               "over_confidence": float((oof - base_f1).mean()),
                               "mean_abs_error": float((oof - base_f1).abs().mean())}
        if float(oof.std()) > 0 and float(base_f1.std()) > 0:
            out["cross_fitted"]["corr_reliability_f1"] = float(np.corrcoef(oof.numpy(), base_f1.numpy())[0, 1])
    for kind in CORRUPTIONS:
        if kind == "other_run_history" and (donors is None or len(donors[0]) == 0):
            out[kind] = None
            continue
        rel, f1, _ = one(*_corrupt(x, mask, kind, rng, donors))
        out[kind] = {"mean_reliability": float(rel.mean()), "mean_set_f1": float(f1.mean()),
                     "over_confidence": float((rel - f1).mean()),
                     "share_reliability_fell": float((rel < base_rel).double().mean()),
                     "share_f1_fell": float((f1 < base_f1).double().mean())}
    return out
