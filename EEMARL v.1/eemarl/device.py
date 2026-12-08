"""Explicit device selection. CUDA requests never silently fall back to CPU."""
import torch

NEURAL_STAGES = {'encoders', 'rl', 'counterfactual', 'smoke', 'repeat-check', 'all'}

def preflight(device):
    if device == 'cpu':
        return {'device': 'cpu', 'torch': torch.__version__}
    if not torch.cuda.is_available():
        raise RuntimeError('CUDA requested but unavailable. Install a CUDA-enabled PyTorch build and check the NVIDIA driver; CPU fallback is disabled. Use --device cpu only for an intentional CPU run.')
    try:
        x = torch.ones((16, 16), device='cuda', requires_grad=True)
        (x @ x).sum().backward()
        torch.cuda.synchronize()
    except Exception as exc:
        raise RuntimeError('CUDA forward/backward preflight failed: ' + str(exc)) from exc
    return {'device': 'cuda', 'gpu': torch.cuda.get_device_name(0),
            'torch': torch.__version__, 'cuda': torch.version.cuda,
            'memory_bytes': torch.cuda.get_device_properties(0).total_memory}
