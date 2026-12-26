# Development correction before evaluation · 2026-12-27 JST

The development note in the [frozen protocol](protocol.json) mixed two statistics. The scratch calculation counted both rooms for the maximum number of jointly correct choices, including rooms whose winners coincide. I also cited 66 as the largest action spread. Independent reconstruction from the January 19 records gave the following hits out of 138, in the fixed order T2, RH2, T4, RH4, T8, RH8.

| Goal | Hits | Range |
| --- | --- | ---: |
| T5 | 96, 71, 105, 86, 83, 84 | 34 |
| RH5 | 83, 72, 90, 89, 70, 79 | 20 |
| T9 | 97, 46, 96, 77, 96, 79 | 51 |
| RH9 | 69, 76, 66, 73, 56, 81 | 25 |

T4 wins both tasks in room 5. Only room 9 has disjoint winners. The strict joint ceilings per learner are **1/1 and 0/1**, the spreads **20–51**. The development accuracy envelope, 5/8 changed actions, copy 341, prior 372 and hindsight 373 of 552 are unchanged. This corrects the development description only. It reduces the evidence for feasibility.

The registered strict rule, thresholds, held-out split, learner and decision are unchanged. The main implementation already requires disjoint winners. No held-out score had been computed at the time of this correction. The test below locks the correction to the development dates.

```sh
uv run python -m unittest test_room_order.RoomOrder.test_development_joint_denominator
```
