# Recheck all solo transfers with enforced probe choices

[Protocol](frontier_enum_protocol.md) · [Results](evidence/frontier_enum.json) · [Calls](evidence/frontier_enum.jsonl)

All 360 decisions parse. Request bodies matched #69 after removing the format field. Independent count-based reconstruction matched every reached prediction. Live reached 70.76% vs 72.64% before, 71.67% private, 72.15% static, 71.46% replay and 72.08% facts. Live minus private is −0.90 points (descriptive interval −2.08 to +0.42). Voluntary routing reached 70.90%. Live missed the screen on both families.

Live chose A 34 times, B 26 and C zero. Only the fact control ever used C. Forcing valid output did not remove positional bias. Next ask the model to express its procedure once as a scoring function, then evaluate the same frozen function on new cases. This second analysis of the same panel is exploratory.

## Reproduction

Run `uv run python frontier_enum.py evidence/frontier_enum.jsonl | diff - evidence/frontier_enum.json`. For fresh local decisions run `uv run python frontier_enum.py runs/frontier_enum-fresh.jsonl --port 18479 --live` using the pinned Ollama models in relay.py. Replay reconstructs stored choices only.
