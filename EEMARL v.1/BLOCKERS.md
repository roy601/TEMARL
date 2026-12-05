# Remaining work before scientific results
1. Full response validation gate and protocol freeze have not been run. The small gate inside smoke is not the full gate.
2. Adopt all 960 production encoder checkpoints on the lab PC. Smoke encoders are tiny validation-only fixtures, never substitutes for them.
3. Run the 2,560 main and 320 diagnostic RL cells, references and response interventions after freeze. No full training has been performed here.
4. Published response-baseline ports remain absent. Existing D1 placement adapters cannot be compared using their old results. Kuwano code exists but is not integrated as a new prediction comparison here. No published-method superiority claim is supported.
5. Broader efficacy/exposure and reward sensitivity training is not implemented as a complete experiment grid. Lure-off and unlimited-budget evaluation are present; they are evaluation interventions, not retrained robustness arms.
6. CAM-LDS does not measure response-conditioned attacker reactions. The response payoff mapping, global exposure, one-step handoff and fixed topology remain assumptions. No real honeypot interaction is measured.

The requested in-place response conversion is separate from these full-study and external-baseline tasks. Do not launch a publication run until these scope limitations are accepted and required comparators/sensitivities are specified.
