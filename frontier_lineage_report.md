# Measure timing, lost experiments and verified inheritance over generations

[Protocol](frontier_lineage_protocol.md) · [Results](evidence/frontier_lineage.json)

In this turnover simulation final distributed copying scored 74.81% vs 79.95% isolated and 79.88% early. Checking distributed inheritance lifted it by 4.31 points (paired interval +1.71 to +6.90), still below isolation. Minority-rule transmission fell from 33.33% to 5.56%. Idle tied isolation despite half as many interventions. Every final arm averaged three origins. Distributed copying retained more behavioral diversity than early copying and performed worse.

Unconditional last-slot copying can overwrite progress by construction. Fixed founder messages and a supplied archive limit the interpretation. An initial failed equality check exposed preliminary output, so the corrected simulation uses fresh seeds and is exploratory. I checked identical message streams in all 12 comparisons. Next remove the supplied theory menu and test whether a scientist can write a law from observations.

## Reproduction

Run `uv run python frontier_lineage.py | diff - evidence/frontier_lineage.json`.
