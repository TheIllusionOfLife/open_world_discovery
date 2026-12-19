# Test model-written arithmetic policies under a bounded interpreter

[Protocol](frontier_formula_protocol.md) · [Results](evidence/frontier_formula.json) · [Calls](evidence/frontier_formula.jsonl)

All 36 proposals failed the scalar contract. Thirty reached the generation limit. The other six wrote a generator expression. The constant fallback yielded 72.99% everywhere with zero optimal blocks. This is a failure to deploy, with no basis for ranking sources.

Twenty first lines included a sum of unweighted group majorities. A formula per group can be recovered in some outputs but equal weighting may invert choices. Next isolate that post-hoc recovery, test development-based verification and examine whether the resulting policy still works when priors change. Never execute generated code.

## Reproduction

Run `uv run python frontier_formula.py evidence/frontier_formula.jsonl | diff - evidence/frontier_formula.json`. For fresh local decisions run `uv run python frontier_formula.py runs/frontier_formula-fresh.jsonl --port 18479 --live` using the pinned Ollama models in relay.py. Replay reconstructs stored choices only.
