"""Does a peer's choice of counterexamples teach observation-dependent sensing?"""

from calendar import monthrange
from collections import defaultdict
import csv
from datetime import date, timedelta
from hashlib import sha256
from io import BytesIO, TextIOWrapper
import json
from math import isfinite
from pathlib import Path
from random import Random
from statistics import fmean
from zipfile import ZipFile

FIELDS = "TEMP SO2 O3 DEWP CO PM2.5 NO2".split()
STARTS = (0, 6, 13, 18)
ARCHIVE = "b04da438b2f331ac0ffd45aebdfec0d20d2367feb5f6948c4b1f7ce1191e33c4"
DATA = Path(__file__).parent / "evidence/air_windows.csv"
ARMS = ("A", "B", "C", "generic", "teacher", "all")


def signs(before, after):
    if before is None or after is None:
        return "-"
    return "".join(
        str(int(y < x if i == 2 else y > x))
        for i, (x, y) in enumerate(zip(before, after, strict=True))
    )


def extract(source, output):
    raw = Path(source).read_bytes()
    if sha256(raw).hexdigest() != ARCHIVE:
        raise ValueError("Wrong UCI 501 archive")
    with ZipFile(BytesIO(raw)) as outer:
        inner = outer.read("PRSA2017_Data_20130301-20170228.zip")
    with ZipFile(BytesIO(inner)) as z, Path(output).open("x", newline="") as out:
        writer = csv.writer(out, lineterminator="\n")
        writer.writerow(["month", "station", "windows"])
        for filename in sorted(z.namelist()):
            if not filename.endswith(".csv"):
                continue
            site = Path(filename).name.split("_")[2]
            readings = {}
            with z.open(filename) as f:
                for row in csv.DictReader(TextIOWrapper(f)):
                    h = int(row["hour"])
                    if h not in STARTS and h - 3 not in STARTS:
                        continue
                    day = date(*(int(row[k]) for k in ("year", "month", "day")))
                    if row["station"] != site or (day, h) in readings:
                        raise ValueError("Unexpected site or repeated timestamp")
                    values = (
                        None
                        if any(row[k] == "NA" for k in FIELDS)
                        else [float(row[k]) for k in FIELDS]
                    )
                    if values is not None and not all(map(isfinite, values)):
                        raise ValueError("Non-finite reading")
                    readings[day, h] = values
            months = defaultdict(list)
            day = date(2013, 3, 1)
            while day < date(2017, 3, 1):
                for h in STARTS:
                    months[day.isoformat()[:7]].append(
                        signs(readings.get((day, h)), readings.get((day, h + 3)))
                    )
                day += timedelta(days=1)
            for month, windows in months.items():
                writer.writerow([month, site, " ".join(windows)])


def load():
    if (
        sha256(DATA.read_bytes()).hexdigest()
        != "158bf3afa7c6f8477bcf0574708aa266c57ddd0f9d86f74503a56dc0e9a0a36b"
    ):
        raise ValueError("Unexpected time series")
    series = defaultdict(dict)
    with DATA.open() as f:
        for rec in csv.DictReader(f):
            m = rec["month"]
            site = rec["station"]
            windows = rec["windows"].split()
            if (
                site in series[m]
                or len(windows) != monthrange(*map(int, m.split("-")))[1] * 4
            ):
                raise ValueError("Station-month coverage mismatch")
            series[m][site] = [tuple(map(int, v)) for v in windows if v != "-"]
    if len(series) != 48 or any(len(sites) != 12 for sites in series.values()):
        raise ValueError("Station network incomplete")
    return series


def counts(rows, k):
    return [sum(r[a + 1] == r[k] for r in rows) for a in range(4)]


def fit(rows, k):
    def best(group):
        hits = counts(group, k)
        return hits.index(max(hits))

    return (
        best([r for r in rows if not r[0]]),
        best([r for r in rows if r[0]]),
        best(rows),
    )


def hit(row, policy, k):
    return int(row[1 + policy[row[0]]] == row[k])


def teach(practice, k):
    if len(practice) != 48:
        raise ValueError("Two warm histories and one teaching pool only")
    pool = practice[16:]
    teacher = fit(pool, k)
    warm = practice[:8], practice[8:16]
    initial = [fit(w, k) for w in warm]

    def top(priority):
        return sorted(range(32), key=lambda i: priority(pool[i]), reverse=True)[:8]

    lessons = [top(lambda r: hit(r, teacher, k) - hit(r, w, k)) for w in initial]
    generic = top(lambda r: min(sum(r[1:5]), 4 - sum(r[1:5])))
    result = []
    for i, w in enumerate(warm):
        ids = dict(A=list(range(8)), B=lessons[1 - i], C=lessons[i], generic=generic)
        policies = {a: fit(w + [pool[j] for j in ix], k) for a, ix in ids.items()}
        policies.update(teacher=teacher, all=fit(w + pool, k))
        result.append(dict(initial=initial[i], indices=ids, policies=policies))
    return result


def evaluate(policy, exam, k):
    n = len(exam)
    totals = counts(exam, k)
    # For each selected action, average its hits over all possible destinations.
    return dict(
        true=sum(hit(r, policy, k) for r in exam) / n,
        pooled=totals[policy[2]] / n,
        permuted=sum(totals[policy[r[0]]] for r in exam) / (n * n),
    )


def average(rows):
    return {key: fmean(r[key] for r in rows) for key in rows[0]}


def cell(rows, k):
    learners = teach(rows[:48], k)
    exam = rows[48:]
    n = len(exam)
    reference = counts(exam, k)
    conditional = [counts([r for r in exam if r[0] == s], k) for s in range(2)]
    stats = []
    for h in learners:
        p = h["policies"]
        b, c = p["B"], p["C"]
        overlap = len(set(h["indices"]["C"]) & set(h["indices"]["B"]))
        row = dict(
            first=sum(r[0] == r[k] for r in exam) / n,
            best_fixed=max(reference) / n,
            adaptive_ceiling=sum(map(max, conditional)) / n,
            overlap=overlap / 8,
            identical=float(overlap == 8),
            same_policy=float(c[:2] == b[:2]),
            changed=sum(c[r[0]] != b[r[0]] for r in exam) / n,
            corrected=sum(hit(r, c, k) > hit(r, b, k) for r in exam) / n,
            harmed=sum(hit(r, c, k) < hit(r, b, k) for r in exam) / n,
        )
        for i, v in enumerate(reference):
            row[FIELDS[i + 1]] = v / n
        for arm in ARMS:
            metrics = evaluate(p[arm], exam, k)
            row[arm] = metrics["true"]
            row[arm + "_pooled"] = metrics["pooled"]
            row[arm + "_permuted"] = metrics["permuted"]
            row[arm + "_gain"] = metrics["true"] - metrics["permuted"]
        stats.append(row)
    return average(stats), dict(
        histories=learners,
        conditional_hits=conditional,
        rises=sum(r[0] for r in exam),
        n=n,
    )


def month_record(sites):
    retained = {s: rows for s, rows in sites.items() if len(rows) >= 64}
    goals = {}
    details = {}
    for k in (5, 6):
        data = {s: cell(r, k) for s, r in retained.items()}
        goals[FIELDS[k]] = average([v[0] for v in data.values()]) if data else None
        details[FIELDS[k]] = {s: v[1] for s, v in data.items()}
    return dict(
        complete={s: len(r) for s, r in sites.items()}, goals=goals, details=details
    )


def compare(months, draws):
    result = {}
    for a, b in (("C", "A"), ("C", "B"), ("B", "A")):
        for suffix in ("", "_gain"):
            delta = [m[a + suffix] - m[b + suffix] for m in months]
            means = sorted(fmean(delta[i] for i in draw) for draw in draws)
            result[a + "-" + b + suffix] = dict(
                pp=round(100 * fmean(delta), 6),
                ci95=[round(100 * means[i], 6) for i in (249, 9749)],
            )
    return result


def pct(metrics):
    return {k: round(v * 100, 6) for k, v in metrics.items()}


def run():
    records = {m: month_record(s) for m, s in sorted(load().items()) if m >= "2014-03"}
    available = [r["goals"] for r in records.values() if all(r["goals"].values())]
    counts_by_site = [n for m in records.values() for n in m["complete"].values()]
    coverage = dict(
        months=len(available),
        station_months=len(counts_by_site),
        dropped=sum(n < 64 for n in counts_by_site),
        missing_windows=sum(
            48 * monthrange(*map(int, m.split("-")))[1] for m in records
        )
        - sum(counts_by_site),
        dropped_complete=sum(n for n in counts_by_site if n < 64),
        held_windows=sum(n - 48 for n in counts_by_site if n >= 64),
    )
    if not available:
        return dict(summary=dict(mechanism=None, coverage=coverage), months=records)
    goals = {g: average([d[g] for d in available]) for g in FIELDS[-2:]}
    months = [average(list(d.values())) for d in available]
    s = average(months)
    rng = Random(383)
    draws = [rng.choices(range(len(months)), k=len(months)) for _ in range(10000)]
    identified = len(months) == 36 and s["identical"] < 1 and s["changed"] > 0
    passed = (
        s["C_gain"] > 0
        and s["C"] > max(s["C_pooled"], s["generic"])
        and all(
            s["C"] - s[arm] >= 0.005
            and s["C_gain"] > s[arm + "_gain"]
            and all(d["C"] > d[arm] for d in goals.values())
            for arm in ("A", "B")
        )
    )
    summary = dict(
        mechanism=passed if identified else None,
        deployment=passed and s["C"] > max(s["teacher"], s["all"])
        if identified
        else None,
        coverage=coverage,
        overall_pct=pct(s),
        contrasts=compare(months, draws),
        goals_pct={g: pct(row) for g, row in goals.items()},
    )
    return dict(summary=summary, months=records)


if __name__ == "__main__":
    print(json.dumps(run(), indent=1))
