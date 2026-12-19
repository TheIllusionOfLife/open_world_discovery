# Compare success, rejection and reusable position messages

[Protocol](frontier_message_protocol.md) · [Results](evidence/frontier_message.json) · [Calls](evidence/frontier_message.jsonl)

Only the numeric method passes. It gives 18/18 correct component decisions and 100% transfer vs 14/18 and 85.35% for private. Success and exclusion each give 73.96%, combining them gives 75.56%. All 90 choices parse. This isolates sensitivity to how equivalent information is expressed. The experimenter did the translation and the 27 procedures reuse the same 18 inputs per condition.

Next make actual peers perform the conversion and separate prior observations from model size.

## Reproduction

Run `uv run python frontier_message.py evidence/frontier_message.jsonl | diff - evidence/frontier_message.json`. For fresh local decisions run `uv run python frontier_message.py runs/frontier_message-fresh.jsonl --port 18479 --live` using the pinned Ollama models in relay.py. Replay reconstructs stored choices only.
