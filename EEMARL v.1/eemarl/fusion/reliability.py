"""Validation-only estimate of next-technique set F1; never uses test targets."""
import torch

def confidence(p):
    # Uncertainty of the most likely technique; do not let many easy negatives dominate.
    q = p.max(-1).values.clamp(1e-6, 1-1e-6)
    entropy = -(q*q.log() + (1-q)*(1-q).log()) / 0.6931471805599453
    return torch.where(q >= 0.3, 1-entropy, torch.zeros_like(q))

@torch.no_grad()
def calibrate(model, validation, device):
    x, mask, y = validation[:3]
    counts = torch.zeros(5, device=device)
    totals = torch.zeros(5, device=device)
    for start in range(0, len(x), 256):
        h = model.history(torch.as_tensor(x[start:start+256], device=device),
                          torch.as_tensor(mask[start:start+256], device=device))
        p = model.head(h).sigmoid()
        target = torch.as_tensor(y[start:start+256], device=device).bool()
        pred = p >= 0.3
        denom = pred.sum(-1) + target.sum(-1)
        quality = 2*(pred & target).sum(-1).float()/denom.clamp_min(1)
        bins = (confidence(p)*5).long().clamp(max=4)
        counts.scatter_add_(0, bins, torch.ones_like(quality))
        totals.scatter_add_(0, bins, quality)
    # Empty bins fall back to state; no test-based extrapolation.
    model.reliability_scores = totals/counts.clamp_min(1)
    return model
