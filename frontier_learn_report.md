# Test whether real calibration labels improve frozen Gemma procedures

[Protocol](frontier_learn_protocol.md) · [Results](evidence/frontier_learn.json) · [Calls](evidence/frontier_learn.jsonl)

Neither model passed. 26B attained 75.36% with correct labels and 75.36% masked, against 75.57% rotated. It produced nine distinct feedback policies and recovered one complete rule. E4B attained 73.07% with feedback versus 74.22% masked and 73.07% rotated. Across 36 calls per profile, 23 E4B and eight 26B responses missed the output contract, including nine and one respectively under accurate labels. The predefined AAA fallback is included. A separate decode confirmed the labels. A direct regrouping of all 2916 world-policy combinations agreed with the evaluator.

These conditional estimates cannot rank models independently of formatting. A shared local server reloaded weights during E4B collection, so avoid throughput comparisons. Use 26B as planned. Next compare transmitting calibration outcomes, exclusions and procedures under a common evidence budget. Use single position judgments to isolate acquisition while keeping deployment unchanged.

## Reproduction

Run `uv run python frontier_learn.py evidence/frontier_learn.jsonl | diff - evidence/frontier_learn.json`. For fresh local decisions run `uv run python frontier_learn.py runs/frontier_learn-fresh.jsonl --port 18479 --live` using the pinned Ollama models in relay.py. Replay reconstructs stored choices only.
