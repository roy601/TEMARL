"""Validation-only estimate of next-technique set F1; never uses test targets."""
import numpy as np
import torch

N_BINS = 5
SET_THRESHOLD = 0.3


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


@torch.no_grad()
def calibrate(model, validation, device):
    """Bin scores = mean per-window set F1 of validation windows in each confidence bin. The counting runs on
    the CPU in float64 (no GPU atomics), so the scores are identical on every run of one stack."""
    x, mask, y = validation[:3]
    p = _probs(model, x, mask, device)
    quality = _set_f1(p, torch.as_tensor(np.asarray(y)).bool())
    bins = _bins(p)
    counts = torch.zeros(N_BINS, dtype=torch.float64).scatter_add_(0, bins, torch.ones_like(quality))
    totals = torch.zeros(N_BINS, dtype=torch.float64).scatter_add_(0, bins, quality)
    # Empty bins fall back to state; no test-based extrapolation.
    model.reliability_scores = (totals/counts.clamp_min(1)).float().to(device)
    model.reliability_counts = counts.long()
    return model


def _corrupt(x, mask, kind, rng):
    """Wrong histories built from the same validation windows. Targets are NOT changed, so a wrong history
    should predict worse; the question is whether its reliability score also falls."""
    x, mask = np.array(x, copy=True), np.array(mask, copy=True)
    n = len(x)
    if kind == "order_shuffled":                       # same techniques, wrong order
        for i in range(n):
            idx = np.flatnonzero(mask[i] > 0)
            if len(idx) > 1:
                x[i, idx] = x[i, rng.permutation(idx)]
    elif kind == "other_window":                       # the history of a different window / run
        perm = rng.permutation(n)
        x, mask = x[perm], mask[perm]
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


CORRUPTIONS = ("order_shuffled", "other_window", "random_techniques", "last_command_only")


@torch.no_grad()
def sensitivity(model, validation, device, seed=0):
    """Validation-only diagnostic (descriptive, never a pass/fail rule and never used for selection): mean
    reliability score and mean actual set F1 for the recorded histories and for four kinds of wrong history,
    the share of windows whose reliability fell, and the over-confidence (reliability minus actual F1).
    A mechanism that detected wrong history would show reliability falling together with F1."""
    x, mask, y = validation[:3]
    target = torch.as_tensor(np.asarray(y)).bool()
    scores = model.reliability_scores.double().cpu()
    rng = np.random.default_rng(seed)

    def one(xc, mc):
        p = _probs(model, xc, mc, device)
        rel = scores[_bins(p)]
        return rel, _set_f1(p, target)

    base_rel, base_f1 = one(x, mask)
    out = {"n_windows": int(len(x)), "bin_counts": [int(c) for c in model.reliability_counts],
           "bin_scores": [float(s) for s in scores],
           "recorded": {"mean_reliability": float(base_rel.mean()), "mean_set_f1": float(base_f1.mean()),
                        "over_confidence": float((base_rel - base_f1).mean())}}
    if len(x) > 2 and float(base_rel.std()) > 0 and float(base_f1.std()) > 0:
        out["recorded"]["corr_reliability_f1"] = float(np.corrcoef(base_rel.numpy(), base_f1.numpy())[0, 1])
    for kind in CORRUPTIONS:
        rel, f1 = one(*_corrupt(x, mask, kind, rng))
        out[kind] = {"mean_reliability": float(rel.mean()), "mean_set_f1": float(f1.mean()),
                     "over_confidence": float((rel - f1).mean()),
                     "share_reliability_fell": float((rel < base_rel).double().mean()),
                     "share_f1_fell": float((f1 < base_f1).double().mean())}
    return out
