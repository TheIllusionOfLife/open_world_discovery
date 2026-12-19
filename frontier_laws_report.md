# Benchmark experiment choice on hidden circuit, cellular and threshold laws

[Protocol](frontier_laws_protocol.md) · [Results](evidence/frontier_laws.json)

All gates pass. Uniform choice reaches 71.63–72.03% across families. Balanced splitting reaches 73.13–76.46% and leaves 3.75–6.51 points against the predictive optimum. A second calculation using counts of correct binary predictions agreed on all 720 development choices.

Conditioning on score spread increases headroom by design. The scientist sees the alternatives, while a fixed decoder handles prediction after the intervention. Next collect two rounds of real private choices, failure feedback and decisions to ask for help. Use only synthetic questions for external consultation.

## Reproduction

Run `uv run python frontier_laws.py | diff - evidence/frontier_laws.json`.
