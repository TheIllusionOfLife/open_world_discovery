# Test isolated cross-family performance after external consultation

[Protocol](frontier_cut_protocol.md) · [Results](evidence/frontier_cut.json) · [Calls](evidence/frontier_cut.jsonl)

The primary screen fails. Live reached 70.69% vs 72.85% before (−2.15 points, paired interval −4.58 to +0.42), 69.93% private, 70.97% static, 71.81% replay and 72.01% fact. Voluntary routing reached 69.93%. Independent scoring from the 360 prompts agreed with all conditional forecasts on reached branches.

Crucial measurement failure: 60/60 live, 58 static, 50 replay and 48 private outputs violated the letter contract. All live deployments used fallback A. No violations in factual or empty controls. These are scores of the deployed fallback system. They cannot establish how much the model learned. Total local tokens by arm were 13,460 live, 13,096 private, 13,296 static, 13,190 replay, 25,800 fact and 9,840 before. Server contention precludes timing comparisons. Next repeat with an identical enum constraint for every condition and label this as a post-hoc repair.

## Reproduction

Run `uv run python frontier_cut.py evidence/frontier_cut.jsonl | diff - evidence/frontier_cut.json`. For fresh local decisions run `uv run python frontier_cut.py runs/frontier_cut-fresh.jsonl --port 18479 --live` using the pinned Ollama models in relay.py. Replay reconstructs stored choices only.
