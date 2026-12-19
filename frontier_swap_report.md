# Control for stage and donor when swapping consultants

[Protocol](frontier_swap_protocol.md) · [Results](evidence/frontier_swap.json) · [Calls](evidence/frontier_swap.jsonl)

New live scored 76.32%, exactly the old live mean. New replay was 73.61%, old replay 76.46%. The new contact contrast shrank to +2.71 points with a zero lower endpoint. The interaction interval spans −6.18 to +10.14. The previous gain is sensitive to replay assignment and the new panel. The changed-contact gate fails.

The same six checkpoints limit generalization. Next test whether dissemination time and verification can amplify or erase mistakes over successive generations using the observed independent proposals.

## Reproduction

Run `uv run python frontier_swap.py evidence/frontier_swap.jsonl | diff - evidence/frontier_swap.json`. For fresh local decisions run `uv run python frontier_swap.py runs/frontier_swap-fresh.jsonl --port 18479 --live` using the pinned Ollama models in relay.py. Replay reconstructs stored choices only.
