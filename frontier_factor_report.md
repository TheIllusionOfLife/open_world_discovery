# Cross peer size and retained calibration history under equal call caps

[Protocol](frontier_factor_protocol.md) · [Results](evidence/frontier_factor.json) · [Calls](evidence/frontier_factor.jsonl)

All six arms scored 71.875%. Each paired contrast collapses to zero in this sample. All 48 revisions parsed but every one missed the root, making downstream choices irrelevant. Only one of 40 first proposals was fully correct (C2), with 7/16 E4B and 3/24 26B format failures. Even that BBB proposal became CBB. Different policies thus led to the same score. No peer passes.

One prior calibration episode and two sizes of Gemma cannot isolate a benefit from independently developing systems. A reassigned answer also changes relevance. Next supply a known correct component and separately measure applicability and execution before expanding the task.

## Reproduction

Run `uv run python frontier_factor.py evidence/frontier_factor.jsonl | diff - evidence/frontier_factor.json`. For fresh local decisions run `uv run python frontier_factor.py runs/frontier_factor-fresh.jsonl --port 18479 --live` using the pinned Ollama models in relay.py. Replay reconstructs stored choices only.
