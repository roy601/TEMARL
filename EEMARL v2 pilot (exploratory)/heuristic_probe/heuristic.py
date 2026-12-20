"""Prediction-informed, myopic heuristic. forward receives exactly the existing actor arrays."""
import torch
from eemarl.envs.env import EEMARLEnv, action_costs, E


class PredictedResponseHeuristic(torch.nn.Module):
    needs_recent = False

    def __init__(self, encoder, cfg):
        super().__init__()
        from eemarl.envs.rules import PRIMARY
        env = EEMARLEnv(cfg, 64, PRIMARY)
        self.register_buffer('weight', encoder.head.weight.detach().clone())
        self.register_buffer('bias', encoder.head.bias.detach().clone())
        self.register_buffer('payoffs', torch.tensor([
            [env.response_score((t,), a) for a in range(E.N_ACTIONS)] for t in range(E.NT)], dtype=torch.float32))
        self.register_buffer('costs', torch.tensor(action_costs(PRIMARY), dtype=torch.float32))
        self.efficacy = cfg.efficacy
        self.aggregation = cfg.aggregation
        for param in self.parameters():
            param.requires_grad_(False)

    def forward(self, local, h, mask, sighted, recent=None):
        finite = torch.isfinite(h).all(-1)
        clean = torch.where(finite.unsqueeze(-1), h, torch.zeros_like(h))
        labels = torch.nn.functional.linear(clean, self.weight, self.bias).sigmoid() >= 0.3
        valid = finite & (clean.abs().sum(-1) > 0) & (mask > 0) & labels.any(-1)
        if self.aggregation == 'max':
            values = torch.where(labels.unsqueeze(-1), self.payoffs, 0.0).amax(-2)
        else:
            values = torch.matmul(labels.float(), self.payoffs) / labels.sum(-1, keepdim=True).clamp_min(1)
        usable = valid & (sighted > 0)
        # One executed response serves every stream last observed in this agent's zone.
        # Costs are charged once per agent, as in the simulator. Arbitration remains external.
        return self.efficacy * (values * usable.unsqueeze(-1)).sum(1) - self.costs
