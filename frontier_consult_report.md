# Collect a live external consultation and isolate portable notebooks

[Protocol](frontier_consult_protocol.md) · [Results](evidence/frontier_consult.json) · [Calls](evidence/frontier_consult.jsonl)

Six method questions received six answers in one approved Claude incognito batch. Completion was observed within 20.8 seconds. The [reviewed exchange](evidence/consultation.json) contains 196 answer words. No incremental fee, human data, new account or public social post. Provider token count and total compute are unknown. The exchange was relayed manually. A hosted model does not establish interaction with a population of independently evolving peers.

All 24 local notebooks were nonempty. A live record explicitly weights by subset size in block 5 while the private record simply averages. Block 3 omits a constant target divisor in its live record. Similar prose may still induce identical behavior. Next measure all records on disjoint cellular and threshold systems with consultation disabled. Compare against no note and factual memory too.

## Reproduction

Run `uv run python frontier_consult.py evidence/frontier_consult.jsonl | diff - evidence/frontier_consult.json`. For fresh local decisions run `uv run python frontier_consult.py runs/frontier_consult-fresh.jsonl --port 18479 --live` using the pinned Ollama models in relay.py. Replay reconstructs stored choices only.
