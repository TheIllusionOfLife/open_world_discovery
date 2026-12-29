"""Count original loader work, including profiles not retained for the summer study."""

from collections import Counter, defaultdict
from hashlib import sha256
from pathlib import Path
import sys
from zipfile import ZipFile
from sounding_choice import ROOT, P

SOURCE = (72206, 72249, 72317, 72456, 72649, 72681, 72662, 72634, 72659)
SHA = "266e8c222b70dccc1dbb44076eea407c5732683e894e20d58e2ac9f3bec1871b"
FULL = (1 << len(P)) - 1


def archive(folder, station, hour=12):
    # Mirror the specified UTC hour, year and standard-level filters in sounding_choice.profiles.
    name = f"USM000{station}-data.txt"
    with ZipFile(folder / (name + ".zip")) as z, z.open(name) as f:
        while b := f.readline():
            if not b.startswith(("#USM000" + str(station)).encode()):
                raise ValueError("station")
            year = int(b[13:17])
            if year > 2026:
                break
            count = int(b[32:36])
            if year < 2025 or int(b[24:26]) != hour:
                for _ in range(count):
                    f.readline()
                continue
            day = b[13:23].decode().replace(" ", "")
            standard = matched = mask = 0
            for _ in range(count):
                r = f.readline()
                if r[:1] != b"1":
                    continue
                standard += 1
                p, rem = divmod(int(r[9:15]), 100)
                if not rem and p in P:
                    matched += 1
                    if int(r[22:27]) not in (-8888, -9999):
                        mask |= 1 << P.index(p)
            yield station, day, standard, matched, mask


def tally(rows, retained, selected):
    totals = Counter()
    summer = Counter()
    groups = defaultdict(Counter)
    sites = defaultdict(Counter)
    seen = set()
    for site, day, standard, matched, mask in rows:
        counts = dict(
            profiles=1,
            slots=len(P),
            available=mask.bit_count(),
            incomplete=int(mask != FULL),
            standard=standard,
            matched=matched,
        )
        totals.update(counts)
        sites[site].update(counts)
        if day[4:6] not in ("06", "07", "08"):
            label = "outside"
        else:
            summer.update(counts)
            if site not in retained:
                label = "excluded"
            elif mask != FULL:
                label = "incomplete"
            elif day.startswith("2026"):
                label = "deployment"
            elif (site, day) in selected:
                label = "verified"
                seen.add((site, day))
            else:
                label = "unselected"
        groups[label].update(counts)
    if seen != selected:
        raise ValueError("missing verification day")
    return dict(all=totals, summer=summer, groups=groups, sites=sites)


def budget(ids, studies, data):
    f = ROOT / "summer_screen.csv"
    if sha256(f.read_bytes()).hexdigest() != SHA:
        raise ValueError("changed screen")
    rows = []
    for line in f.read_text().splitlines():
        s, d, n, k, m = line.split(",")
        rows.append((int(s), d, int(n), int(k), int(m)))
    valid = [
        (s, d)
        for s, d, n, k, m in rows
        if s in ids and d[4:6] in ("06", "07", "08") and m == FULL
    ]
    expected = [(s, d) for s, group in zip(ids, data, strict=True) for d, _ in group]
    if valid != expected:
        raise ValueError("selection mismatch")
    counts = Counter((s, d[:6]) for s, d, n, k, m in rows if m == FULL)
    eligible = [
        s
        for s in SOURCE
        if min(counts[s, f"{y}0{month}"] for y in (2025, 2026) for month in (6, 7, 8))
        >= 12
    ]
    if eligible != list(ids):
        raise ValueError("station screen mismatch")
    return tally(
        rows,
        set(ids),
        {(s, d) for s, h in zip(ids, studies, strict=True) for d in h["days"]},
    )


if __name__ == "__main__":
    for site in SOURCE:
        for row in archive(Path(sys.argv[1]), site):
            print(*row, sep=",")
