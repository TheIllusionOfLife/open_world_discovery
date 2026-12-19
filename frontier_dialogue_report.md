# Compare real critiques, replay, voting and partner exchange

[Protocol](frontier_dialogue_protocol.md) · [Results](evidence/frontier_dialogue.json) · [Calls](evidence/frontier_dialogue.jsonl)

Across six groups, initial accuracy was 70.49%. Interactive group deployment reached 79.93%, replay 80.00% and independent vote 75.49%. Solo scores were 78.13%, 78.13% and 78.26%. Neither primary comparison passes. Five live groups selected the unweighted formula. Similar scores can conceal different recommendations.

Reconnection yielded 78.82% live vs 74.03% replay (+4.79 points, descriptive interval +0.28 to +10.14). Two replay blocks picked the minority count. The exchange uses a later stage, a changed draft and a new panel simultaneously. Next repeat at fixed stage against both old and new contacts with matched message budgets before inferring a partner effect.

## Reproduction

Run `uv run python frontier_dialogue.py evidence/frontier_dialogue.jsonl | diff - evidence/frontier_dialogue.json`. For fresh local decisions run `uv run python frontier_dialogue.py runs/frontier_dialogue-fresh.jsonl --port 18479 --live` using the pinned Ollama models in relay.py. Replay reconstructs stored choices only.
