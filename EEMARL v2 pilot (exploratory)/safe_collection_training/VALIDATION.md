# Implementation validation

Development hardware supports CPU Torch 2.10.0, Python 3.13 and NumPy. CUDA validation is performed by the PC1 script before its full run.

- All 10 training tests passed. They include exact uninterrupted/resumed actor tensors, validation curves and episode rows for both learners.
- CPU smoke passed for both learners.
- Two persistent spawned worker jobs completed through the same cell entry point as the main pilot. Saved actors reproduced all evaluation rows exactly.
- Separate stress cells completed 8,192 joint decisions for MAPPO and independent IPPO on CL1 seed 0. They used the full pilot's network, rollout length, eight environments, four PPO epochs and four minibatches, with reduced selection/evaluation bundle counts. Both selected actors reproduced their final rows exactly.
- The final display-only change allows temporary Windows progress-file read locks without interrupting training. Tests and spawned-worker smoke were repeated after that change.
- The PowerShell runner parsed successfully.
- Existing mission code and audit outputs were preserved. The safe collection environment's 23-test suite is also included in the PC1 run sequence.

Stress artifacts are temporary development artifacts. Their scores are not full pilot results or evidence of algorithm superiority. The 50 full-size cells have not run here.
