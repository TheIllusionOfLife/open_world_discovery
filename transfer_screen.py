import json
from transfer_discord import exact_hit
from transfer_community import optimal


def match(h, shift):
    return (1 - shift) * h + shift * (1 - h) / 3


def policy(h, fallback):
    accept = h * 0.9**2 + (1 - h) * 0.55**2
    correct = h * 0.9**3 + (1 - h) * 0.55**3
    blind = 0.55 + 0.35 * h
    return dict(
        gate=correct + (1 - accept) * fallback,
        blind=blind,
        coin=accept * blind + (1 - accept) * fallback,
        oracle=h * 0.9 + (1 - h) * fallback,
        accept=accept,
    )


def run():
    h = exact_hit(6)
    return dict(
        solo=optimal(6),
        **{
            name: dict(
                **policy(match(h, s), optimal(4)),
                full_charge=policy(match(h, s), optimal(2))["gate"],
            )
            for name, s in [("compatible", 0), ("incompatible", 1), ("pooled", 0.25)]
        },
    )


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
