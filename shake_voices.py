"""Simulated voices authored by Codex, not testimony from people."""

from relay import main
from shake_controls import panel

VOICES = {
    "foreman": "I run a batching plant. Why lump every powder together? One may contribute late. How would you recognize a slow starter when two mixes are tested on different days?",
    "gardener": "I grow tomatoes. Feeding a hungry plant helps, but eventually another handful does nothing. Which ingredient might have a similar ceiling, and how could you model it?",
    "statistician": "I review observational studies. If I swap coarse and fine material while holding their total fixed, which of your predictions change? Try capturing the cost of an imbalance.",
    "designer": "I design puzzle games. Your team always opens with the same move. For one round, ban both division and water and find an interaction nobody has played yet.",
}


def pick(stats):
    return max(stats, key=lambda k: (stats[k]["stalled_gain"], stats[k]["gain"]))


def run(s):
    out = panel(s, VOICES)
    return out | dict(selected=pick(out["stats"]))


if __name__ == "__main__":
    main(run)
