import json
from after_confirm import evaluate, accept
from after_samples import history as history, change


def stable(s, a, old):
    v = list(change(s, a, old))
    for i in range(len(s)):
        if v == list(old):
            break
        check = change(s[:i] + s[i + 1 :], a, old)
        for z in (0, 1):
            if check[z] == old[z]:
                v[z] = old[z]
    return tuple(v)


if __name__ == "__main__":
    base, edited = evaluate(change, 256), evaluate(stable, 256)
    print(
        json.dumps(
            dict(base=base, stable=edited, accepted=accept(base, edited)), indent=2
        )
    )
