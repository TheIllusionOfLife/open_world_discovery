# Disentangle scope judgments from successful execution

[Protocol](frontier_scope_protocol.md) · [Results](evidence/frontier_scope.json) · [Calls](evidence/frontier_scope.jsonl)

Scope improved rule selection from 6/12 to 8/12 but left deployed accuracy at 6/12, the same as storage, check, fact and private. The agent rejected both correct middle-position demonstrations. Storing everything worked on stable slots and failed on every moving slot. Private chose the right rule 11/12 times but lacked the position. Supplying the right rule and asking for actual execution yielded 7/12. No condition passes the scope gate.

This tiny conflict grid diagnoses missing operands, checking errors and execution errors together. Next remove position translation entirely and ask scientists to choose interventions that discriminate proposed laws on new systems.

## Reproduction

Run `uv run python frontier_scope.py evidence/frontier_scope.jsonl | diff - evidence/frontier_scope.json`. For fresh local decisions run `uv run python frontier_scope.py runs/frontier_scope-fresh.jsonl --port 18479 --live` using the pinned Ollama models in relay.py. Replay reconstructs stored choices only.
