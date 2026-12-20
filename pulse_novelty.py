import json
from shake_lab import errors, rmse
from shake_plateau import saved

# Fictional voices written before scoring either new domain.
CARDS = (
    "I edit photographs. A bright corner can dominate the entire picture. Try compressing a broad range so the dim end finally becomes visible.",
    "I repair clocks. Sometimes it is the difference between two rates that matters. Look for a mismatch instead of another bigger total.",
    "I organize a relay race. A team advances only when both runners do their part. Try an interaction that disappears when either input vanishes.",
    "I staff a ticket counter. At some point a second queue opens and the slope changes. Replace one smooth trend with a bend near a typical value.",
)
CHAT = (
    "I spent the morning reading a postcard from my cousin. It showed a blue bicycle leaning on a wall beside a little street cafe.",
    "My neighbor was carrying an umbrella on the bus. We talked about a violinist playing beside the station and the color of his scarf.",
)


def distinct(vectors):
    kept = []
    for v in vectors:
        if all(
            rmse([a - b for a, b in zip(v, w, strict=True)]) > 0.00001 for w in kept
        ):
            kept.append(v)
    return len(kept)


def run():
    results = []
    for x in saved("plateau")["traces"]:
        i = x["i"]
        formulas = [r["expr"] for r in x["history"]]
        base = errors(i, "0")
        vectors = [
            [a - b for a, b in zip(base, errors(i, p), strict=True)] for p in formulas
        ]
        results.append(
            dict(
                i=i,
                stalled=x["stalled"],
                text=len({f.replace(" ", "") for f in formulas}),
                effective=distinct(vectors),
            )
        )
    return dict(
        text=sum(r["text"] for r in results),
        effective=sum(r["effective"] for r in results),
        rows=results,
    )


if __name__ == "__main__":
    print(json.dumps(run(), indent=2, ensure_ascii=False))
