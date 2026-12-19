# Audit every menu order, account for resources and review both blueprints

[Protocol](frontier_audit_protocol.md) · [Results](evidence/frontier_audit.json) · [Calls](evidence/frontier_audit.jsonl)

All 4,500 archived forecast comparisons agree with independent target computation. On exhaustive reordering live reached 72.18% vs 66.29% for each control. All +5.89 points came from one of six histories. Its retained note specifically recommended asymmetric inputs. Only three of the 216 choices departed from A, all in that history. No live history selected one physical action in all orders. The paired interval starts at zero. The robustness gate fails.

The [Japanese review](frontier_review_ja.md) maps the findings to #45–48. Two manually relayed consultations, 1,588 local calls and 307,025 local tokens are recorded. [Ledger](evidence/frontier_ledger.json) reports actual usage separately from matched standalone paths. For the final transfer each active arm costs 48 local calls including shared practice and question opportunities plus 300 deployment measurements. Live uses 12,417 local tokens, 591 per task with perfect predictions. Only 10 of 60 tasks leave a unique fit, even though 21 predict all held-out points. Provider compute, electricity and operator time are excluded. Do not call these independent scientific discoveries.

Run `uv run python frontier_ledger.py --export runs/events-v1` on a fresh path to create SQLite and JSONL. The export includes physical calls with raw-log keys, both external batches and 660 solver deployments. Tool counts cover the primary solo panels and circuit practice. Other simulations and shared controls are accounted for in their study reports, not converted into model calls. The SQLite and JSONL records matched exactly. Offline replay never contacts Claude.

Next require order-invariant physical actions and headroom over fixed designs before attributing benefits to consultation. The pilot does not support scaling the current interface.

## Reproduction

Run `uv run python frontier_audit.py evidence/frontier_audit.jsonl | diff - evidence/frontier_audit.json`. For fresh local decisions run `uv run python frontier_audit.py runs/frontier_audit-fresh.jsonl --port 18479 --live` using the pinned Ollama models in relay.py. Replay reconstructs stored choices only.
