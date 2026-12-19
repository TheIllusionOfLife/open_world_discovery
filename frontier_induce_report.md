# Ask the scientist to infer equations from chosen observations

[Protocol](frontier_induce_protocol.md) · [Results](evidence/frontier_induce.json) · [Calls](evidence/frontier_induce.jsonl)

No complete discovery in 18 attempts. Active reached 28.67%, diagonal 20%, spread 12%. All six diagonal expressions fit the five observations yet failed elsewhere. Asymmetric probes identify each calibration law within the generator. In the spread arm two proposals were invalid and every remaining proposal contradicted at least one measurement. For example x+y+min(x,y) fits the first active trace but fails when y is smaller than x.

The transfer gate fails. Stop scaling direct generation. Next diagnose a bounded repair using only known residuals and compare with a solver that never sees the AI proposals. Keep the generator hidden and count ambiguity explicitly.

## Reproduction

Run `uv run python frontier_induce.py evidence/frontier_induce.jsonl | diff - evidence/frontier_induce.json`. For fresh local decisions run `uv run python frontier_induce.py runs/frontier_induce-fresh.jsonl --port 18479 --live` using the pinned Ollama models in relay.py. Replay reconstructs stored choices only.
