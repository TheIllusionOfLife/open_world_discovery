"""Expected transfer gain from teaching on unlabeled forecast disputes."""

from fractions import Fraction as F
from hashlib import sha256
import json
from math import comb
from statistics import mean
import cold_probe as c
from sounding_choice import ROOT, read
import summer_screen as s

SITES = [91285, 72201, 72357, 72597, 72493, 72694, 72403, 72528, 72210, 72518]
SHA = "e7c375493b57897d995fdcc6a34fe54943499d1692abe79b610a2f480a11079d"
MASK = "cf65ce7d02ea65408ffc968a293f1403cba1947ac6a82bfaa6ef6cb7e116bd95"
K = 12


def screen(book, h):
    i = book.encode(100, h[100])
    return tuple(book.decoder[100, r, i, book.encode(r, h[r])] for r in (70, 50))


def prob(w, loss, t, k):
    """Strict majority among non-tied cases drawn without replacement."""
    numerator = sum(
        comb(w, i) * comb(loss, j) * comb(t, k - i - j)
        for i in range(1, min(w, k) + 1)
        for j in range(min(i - 1, loss, k - i) + 1)
    )
    return F(numerator, comb(w + loss + t, k))


def training(w, loss, d, n):
    if not (0 <= w + loss <= d <= n and n >= K):
        raise ValueError("invalid pool")
    # If the disputes run out, all additional cases are prediction ties.
    pool = max(K, d)
    return dict(
        selected=prob(w, loss, pool - w - loss, K),
        uniform=prob(w, loss, n - w - loss, K),
        information=F(K * (w + loss), pool),
        baseline=F(K * (w + loss), n),
    )


def evaluate(book, rows):
    practice = [h for day, h in rows if day.startswith("2025")]
    later = [h for day, h in rows if day.startswith("2026")]
    pairs = [screen(book, h) for h in practice]
    disagree = [i for i, (a, b) in enumerate(pairs) if a != b]

    # Only the proxy uses the precise values of the three available temperatures.
    def value(i, truth):
        a, b = pairs[i]
        return int(b == truth) - int(a == truth)

    proxy = sum(
        value(i, min((100, 70, 50), key=practice[i].__getitem__)) for i in disagree
    )
    # Offline potential outcomes for exact integration. Agreements have zero contrast.
    effects = [value(i, c.target(practice[i])) for i in disagree]
    w, loss = effects.count(1), effects.count(-1)
    r = training(w, loss, len(disagree), len(practice))
    ps = dict(
        selected=r["selected"],
        uniform=r["uniform"],
        always=1,
        never=0,
        proxy=int(proxy > 0),
        all_labels=int(w > loss),
    )
    truth = [c.target(h) for h in later]
    forecasts = [screen(book, h) for h in later]
    hits = [sum(pair[j] == y for pair, y in zip(forecasts, truth)) for j in (0, 1)]
    ps["oracle"] = int(hits[1] > hits[0])
    acc = {
        k: F(hits[0] + probability * (hits[1] - hits[0]), len(later))
        for k, probability in ps.items()
    }
    return dict(
        n=len(practice),
        d=len(disagree),
        wins=w,
        losses=loss,
        proxy_net=proxy,
        expected=r,
        accept=ps,
        deployment=len(later),
        hits=hits,
        accuracy=acc,
    )


def data():
    return read(ROOT / "disputed_days.csv", SHA, [(i, 2025, 2026) for i in SITES])


def inventory(groups):
    f = ROOT / "disputed_screen.csv"
    if sha256(f.read_bytes()).hexdigest() != MASK:
        raise ValueError("screen digest")
    rows = []
    for line in f.read_text().splitlines():
        site, d, n, k, mask = line.split(",")
        rows.append((int(site), d, int(n), int(k), int(mask)))
    valid = [
        (i, d) for i, d, n, k, m in rows if m == s.FULL and d[4:6] in ("06", "07", "08")
    ]
    if valid != [(i, d) for i, r in zip(SITES, groups, strict=True) for d, _ in r]:
        raise ValueError("eligibility")
    x = s.tally(rows, set(SITES), set())
    return {k: x[k] for k in ("all", "summer")}


def run():
    book = c.fit(c.load()[0])
    groups = data()
    stats = [evaluate(book, r) for r in groups]
    keys = stats[0]["accuracy"]
    accuracy = {k: mean(v["accuracy"][k] for v in stats) for k in keys}
    gain = {k: accuracy["selected"] - a for k, a in accuracy.items()}
    info = {
        k: sum(v["expected"][k] for v in stats) for k in ("information", "baseline")
    }
    net = [v["accuracy"]["selected"] - v["accuracy"]["uniform"] for v in stats]
    passed = (
        gain["uniform"] >= F(1, 200) and info["information"] >= 2 * info["baseline"]
    )
    pay = passed and min(gain[k] for k in ("proxy", "always", "never")) >= F(1, 200)
    return dict(
        summary=dict(
            train=sum(v["n"] for v in stats),
            disputes=sum(v["d"] for v in stats),
            n=sum(v["deployment"] for v in stats),
            info=info,
            accuracy=accuracy,
            gain=gain,
            passed=passed,
            pay=pay,
        ),
        net=net,
        omit=[mean(net[:i] + net[i + 1 :]) for i in range(len(stats))],
        sites=dict(zip(SITES, stats)),
        screen=inventory(groups),
    )


def render():
    return json.dumps(run(), separators=(",", ":"), default=float, allow_nan=False)


if __name__ == "__main__":
    print(render())
