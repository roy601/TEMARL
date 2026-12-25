# Compute and efficiency (EEMARL v.1 CAM-LDS study, PC 1)

Stack (RUN_STACK.json): NVIDIA GeForce RTX 4080 SUPER, CUDA 12.4, cuDNN 90100, torch 2.4.1+cu124, numpy 2.5.2, Python 3.12.3, Windows-11-10.0.26300-SP0, Intel64 Family 6 Model 183 Stepping 1, GenuineIntel; deterministic algorithms: True. Per-cell record: {"python": "3.12.3", "numpy": "2.5.2", "torch": "2.4.1+cu124", "platform": "Windows-11-10.0.26300-SP0", "machine": "AMD64", "processor": "Intel64 Family 6 Model 183 Stepping 1, GenuineIntel", "cpu_count": 28, "torch_threads": 1}, device cuda.

Response cost in the result tables is the simulator's abstract defence-resource score, not compute cost or money.

| arm | cells | env steps per cell | PPO updates | train s per cell (median [IQR]) | total GPU-hours (sum of cells) | encoder params | actor params | critic params | best checkpoint = final update |
|---|---|---|---|---|---|---|---|---|---|
| allpos_MAPPO | 320 | [1998848] | [488] | 324 [322, 327] | 28.8 | 77713 | 23622 | 42249 | 45/320 |
| allpos_IPPO | 320 | [1998848] | [488] | 331 [329, 334] | 29.4 | 77713 | 23622 | 37699 | 53/320 |
| lstm_MAPPO | 320 | [1998848] | [488] | 329 [327, 331] | 29.3 | 77793 | 23622 | 42249 | 43/320 |
| lstm_IPPO | 320 | [1998848] | [488] | 335 [333, 338] | 29.8 | 77793 | 23622 | 37699 | 39/320 |
| gru_MAPPO | 320 | [1998848] | [488] | 329 [326, 331] | 29.2 | 77920 | 23622 | 42249 | 48/320 |
| gru_IPPO | 320 | [1998848] | [488] | 336 [334, 339] | 29.9 | 77920 | 23622 | 37699 | 49/320 |
| NoHistory_MAPPO | 320 | [1998848] | [488] | 239 [237, 240] | 21.2 | 0 | 23622 | 42249 | 64/320 |
| NoHistory_IPPO | 320 | [1998848] | [488] | 246 [244, 247] | 21.9 | 0 | 23622 | 37699 | 62/320 |
| allpos_concat_MAPPO | 320 | [1998848] | [488] | 192 [191, 195] | 17.2 | 77713 | 23638 | 42249 | 71/320 |

Not measured: per-decision inference latency, batch throughput, peak GPU memory, host RAM (no run recorded them). Encoder training time per checkpoint: see the encoder records (results_standalone/encoders, PC 1) — not aggregated here.
Checkpoint rule (PROTOCOL.md, frozen 2026-12-07, before any test opening): highest validation E1, then eligible validation P1, then earliest checkpoint.
