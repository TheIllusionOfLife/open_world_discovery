# Measure voluntary consultation after failed interventions

[Protocol](frontier_questions_protocol.md) · [Results](evidence/frontier_questions.json) · [Calls](evidence/frontier_questions.jsonl)

All six questions are synthetic and ask for a method. Four scientists opted to consult, all after one miss. The only scientist missing twice chose private reflection. The repeated-failure stratum is too small to satisfy the decision rule. Similar wording also gives little scope for personalization.

Preserve all six questions for forced external consultation. Freeze a matched passive rotation, literature and reflection comparison. Evaluate voluntary routing separately and avoid attributing success to help seeking alone.

## Reproduction

Run `uv run python frontier_questions.py evidence/frontier_questions.jsonl | diff - evidence/frontier_questions.json`. For fresh local decisions run `uv run python frontier_questions.py runs/frontier_questions-fresh.jsonl --port 18479 --live` using the pinned Ollama models in relay.py. Replay reconstructs stored choices only.
