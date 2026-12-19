# Test two episodes of consultation on unseen nonlinear laws

[Protocol](frontier_second_protocol.md) · [Results](evidence/frontier_second.json) · [Calls](evidence/frontier_second.jsonl)

The second [external exchange](evidence/consultation2.json) produced six reviewed answers within 10.25 seconds. Four replies exceeded the requested short style (35–37 words), all within the safety cap. No additional fee. Each local scientist retained its own revised method. The first six log entries match the sealed question prefix. The original live run resumed that prefix. A fresh local run requires identical questions to use the stored responses.

All 66 valid selections chose A. Every condition reached 52.60% and 21/60 perfect tasks (58 distinct target strings), versus 66.29% expected at random and 100% with fixed spread. Some notes explicitly recommend asymmetric points, yet the action never changed within a block. The intersection gate fails. This diagnoses a policy interface bottleneck. Next audit all six display orders, recompute the scores from archived predictions and consolidate costs and decisions.

## Reproduction

Run `uv run python frontier_second.py evidence/frontier_second.jsonl | diff - evidence/frontier_second.json`. For fresh local decisions run `uv run python frontier_second.py runs/frontier_second-fresh.jsonl --port 18479 --live` using the pinned Ollama models in relay.py. Replay reconstructs stored choices only.
