import unittest
import after_labels as study


class TestStudy(unittest.TestCase):
    def test_information_order(self):
        for r in list(study.inputs().values()):
            z = study.bounds(r)
            for a, b in zip(study.LEVELS, study.LEVELS[1:]):
                self.assertLessEqual(z[a], z[b] + 1e-10)

    def test_perfect_label(self):
        r = [((0, 0, 1), 0, 1), ((0, 0, 1), 1, 3)]
        self.assertAlmostEqual(study.prob(r, (0, 0, 1)), 0.75)

    def test_partition(self):
        h = list(study.inputs().values())[0]
        models = study.models(h)
        self.assertTrue(all(study.distance(x, models[0]) == 0 for x in models))
        self.assertGreater(len(models), 1)

    def test_pilot_from_recorded_messages(self):
        import json
        import collections
        import statistics
        import math
        from pathlib import Path

        def read(k):
            return json.loads(Path(f"evidence/after_{k}.json").read_text())["result"]

        def log(k):
            return {
                r["key"]: r
                for r in map(
                    json.loads,
                    Path(f"evidence/after_{k}.jsonl").read_text().splitlines(),
                )
            }

        f, s = log("first"), log("second")

        def answer(row):
            return "ABC".index(row["raw"].strip()) if row["reason"] == "stop" else None

        agg = collections.defaultdict(list)
        for r in read("second")["records"]:
            i, j, k = r["i"], r["j"], r["k"]
            name = f"{i}/{j}/{k}"
            if "muse/first/" + name not in f:
                assert (
                    k == "C"
                    and read("notes")["rows"][i]["B"] == read("notes")["rows"][i]["C"]
                )
                name = name[:-1] + "B"
            row = f["muse/first/" + name]
            a = answer(row)
            assert r["first"] == a
            prompt = row["body"]["messages"][0]["content"]
            table = [
                x.split()
                for x in prompt.split("ABC target weight\n")[1]
                .split("\nWhich")[0]
                .splitlines()
            ]
            assert len(table) == 8 + 8 * j
            steps = (
                [answer(s[f"muse/second/{name}/{v}"]) for v in ["None", "0", "1"]]
                if a is not None
                else [None] * 3
            )
            assert steps == r["moves"]
            for t in ("one", "true", "pre", "swap"):
                counts = collections.defaultdict(collections.Counter)
                for x, y, w in table:
                    z = int(x[a]) if a is not None else 0
                    nxt = (
                        None
                        if t == "one"
                        else steps[{"true": 1 + z, "pre": 0, "swap": 2 - z}[t]]
                    )
                    counts[z, x[nxt] if nxt is not None else "-"][y] += int(w)
                value = sum(max(c.values()) for c in counts.values()) / sum(
                    sum(c.values()) for c in counts.values()
                )
                assert math.isclose(value, r[t])
                agg[k, t].append(value)
        for key, values in agg.items():
            assert len(values) == 24
            self.assertAlmostEqual(
                statistics.mean(values), read("second")["summary"][key[0]][key[1]]
            )
