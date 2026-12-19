# Validate recovered arithmetic and stress it with a prior shift

[Protocol](frontier_verify_protocol.md) · [Results](evidence/frontier_verify.json)

23/36 candidates passed the development check. Verification lifted stored utility from 75.66% to 77.25% (+1.59 points), mostly by rejecting bad blank proposals. Replicating rows under a changed prior yielded 83.50% versus 83.67% stale. Neither improvement met two points. The exact weighted upper bound was 86.17%. Verified fact at 79.38% exceeded live at 76.94%.

Twenty candidates average group accuracies without weighting. Only three recover the count formula. No autonomous repair is demonstrated. Next make these real disagreements the basis of a two-way peer test with aggregation, matched replay and partner exchange.

## Reproduction

Run `uv run python frontier_verify.py | diff - evidence/frontier_verify.json`.
