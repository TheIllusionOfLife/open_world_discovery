# Separate residual repair from search alone in 1435 hypotheses

[Protocol](frontier_repair_protocol.md) · [Results](evidence/frontier_repair.json)

Asymmetric measurements left exactly one function and recovered 100% with or without the model proposal. Diagonal measurements left 27.67 possibilities on average. They reached 20% by retaining empirical fits and 4% by lexical search alone. Active measurements reached 68% after repair and exactly 68% from search alone. No proposal advantage on the informative arm.

The search space contains each target by design. Only the solver diagnostic advances. Next freeze it and ask whether previous external consultation and another learning episode can improve the selection of interventions on hidden nonlinear laws. Compare with fixed and randomized experiments.

## Reproduction

Run `uv run python frontier_repair.py | diff - evidence/frontier_repair.json`.
