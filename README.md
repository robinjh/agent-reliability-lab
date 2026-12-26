![Agent Reliability Lab](docs/cover.svg)

# Agent Reliability Lab
Deterministic simulated agent/connector faults; no real accounts, services or external effects.

## Findings
240 injected cases per policy (12 categories, 20 each); guarded policy had zero duplicate effects, unauthorized effects, wrong resource effects and false success reports on these fixtures. 20 unknown outcomes correctly remained unconfirmed. Naive baseline was deliberately simple. A separate 48-row previously measured code-answer agreement replay is a diagnostic, not proof of correctness.

## Reproduce
Python 3.10+ standard library. `python -B -m unittest -v` and `python -B validate.py` verify the stored mock event logs and replay counts. `python reliability.py --mock-only` generates a mock-only run; use a separate copy if preserving checked results. Generic agent simulation, not a deployed service.


## Publication scope
Personal educational home-lab project, AI-assisted implementation and verification. Results are limited to the stated experiments, not production guarantees. Original implementation and approved synthetic fixtures/aggregate measurements are published; private data and third-party model weights, binaries and media are not. Dependencies and upstream sources retain their own licenses. No open-source license is granted for the original code by this portfolio publication.

**Verification:** [local checks and limits](VERIFICATION.md).
