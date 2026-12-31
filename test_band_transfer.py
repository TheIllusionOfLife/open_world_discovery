"""Design, negative controls, gating and offline replication for band_transfer."""

import json
from itertools import combinations
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import band_transfer as b


class Design(unittest.TestCase):
    def test_distinct_evidence_and_unique_identification(self):
        panels = b.panels()
        screen, execution, pilot = panels.values()
        self.assertEqual([len(screen), len(execution), len(pilot)], [12, 10, 24])
        sets = [set(x.pair for x in group) for group in panels.values()]
        self.assertEqual(list(map(len, sets)), [12, 10, 12])
        self.assertEqual(len(sets[0] & sets[1]), 6)
        self.assertFalse(sets[2] & (sets[0] | sets[1]))
        boards, tables = set(), set()
        for group in panels.values():
            for x in group:
                self.assertEqual(
                    [
                        a
                        for a in combinations("ABCDEFGH", 2)
                        if all(
                            (len(set(a) & set(w)) == 1) == light for w, light in x.cal
                        )
                    ],
                    [x.pair],
                )
                self.assertNotIn(frozenset(x.cal), tables)
                tables.add(frozenset(x.cal))
                self.assertNotIn(frozenset(x.sites), boards)
                boards.add(frozenset(x.sites))
                self.assertEqual(len(set(x.sites)), 4)
                for r in range(2):
                    counts = [
                        len(set(x.pair) & set(s)) for s in x.sites[2 * r : 2 * r + 2]
                    ]
                    self.assertEqual(
                        sorted(counts), [0, 1] if x.family == 0 else [1, 2]
                    )
                    self.assertEqual(counts[x.good(r)], 1)
                self.assertEqual(x.flip, x.good(0) != x.good(1))
        for x, y in zip(pilot[::2], pilot[1::2]):
            self.assertEqual((x.pair, x.i), (y.pair, y.i))
            self.assertNotEqual(x.flip, y.flip)
            training = b.practice(x)
            self.assertEqual(
                len(set(w for u in [x, y, *training] for w, _ in u.cal)), 32
            )
            self.assertEqual(len(set(w for u in [x, y] for w in u.sites)), 8)
            self.assertTrue(all(len(w) == 2 for u in training for w in u.sites))

    def test_layouts_and_structural_headroom(self):
        for split, xs in b.panels().items():
            for x in xs:
                self.assertEqual(len({b.prompt(x, 0, k, "") for k in range(8)}), 8)
                for r in (0, 1):
                    self.assertEqual(sum(b.target(x, r, k) == "X" for k in range(8)), 4)
                    self.assertEqual(
                        sum(b.target(x, r, k) == b.menu(k)[0] for k in range(8)), 4
                    )
            for a in b.design(split, xs):
                self.assertTrue(a["pass"], a)
                self.assertEqual(a["label"], 0.5)
                self.assertEqual(a["position"], 0.5)
                if split == "pilot":
                    self.assertEqual(a["fixed"], 0.875)
                    self.assertEqual(a["swap"], 0.75)
                    self.assertEqual(a["single"], 0.875)

    def test_blocked_and_correctable(self):
        calls = []

        def fails(key, prompt, menu):
            calls.append(key)
            return ""

        result = b.study(fails)
        self.assertFalse(result["screen"]["pass"])
        self.assertEqual(len(calls), 96)
        self.assertNotIn("execution", result)
        self.assertNotIn("pilot", result)

        def scripted(key, prompt, menu):
            step, arm, i, r, k = key.split("/")
            x = b.panels()[step][int(i)]
            return b.target(x, int(r), int(k) ^ (arm == "solo" and int(i) < 4))

        result = b.gate("screen", b.panels()["screen"], scripted)
        self.assertEqual(result["corrected"], 4)
        self.assertTrue(result["pass"])
        self.assertTrue(b.gate("execution", b.panels()["execution"], scripted)["pass"])

    def test_upper_bound_on_repair_is_per_instrument(self):
        # Missing solo responses could both be wrong. A valid correct layout
        # precludes a repeated error. Any known procedural error precludes repair.
        u = [
            [[None, None], [None, False]],
            [[False, None], [True, None]],
            [[None, True], [False, True]],
        ]
        v = [
            [[None, True], [True, None]],
            [[None, True], [False, None]],
            [[True, True], [True, True]],
        ]
        self.assertEqual(b.possible_repairs(u, v), {0: [0, 1]})

    def test_information_sets_and_swap(self):
        for x in b.panels()["pilot"]:
            seen = set()

            def oracle(key, prompt, menu):
                self.assertNotIn(key, seen)
                seen.add(key)
                if menu[0] in "XY":
                    return b.target(x, int(key.split("/")[-1]), x.layout)
                return "ACTIVE" if "lamp read FLASH" in prompt else "QUIET"

            row = b.evaluate(x, "B", "note", oracle)
            self.assertEqual(row["correct"], 4)
            self.assertEqual(row["swap"], 2 if x.flip else 4)
            self.assertEqual(len(seen), 8 if x.flip else 6)
            row = b.evaluate(x, "B", "", lambda *_: "")
            self.assertEqual((row["correct"], row["swap"], row["invalid"]), (0, 0, 2))

    def test_fixed_check_and_recursive_check(self):
        x = b.panels()["pilot"][0]
        old = "check my own rule"
        a, bb, c = [b.revision(b.practice(x)[1], arm, old) for arm in "ABC"]
        self.assertTrue(all(old in msg for msg in [a, bb, c]))
        self.assertNotIn("Analyst", a)
        self.assertIn("Analyst", bb)
        self.assertEqual(b.revision(x, "B", ""), b.revision(x, "C", ""))
        self.assertEqual(bb.replace(b.CHECK, old), c)

    def test_witness_and_ceiling(self):
        xs = b.panels()["pilot"]

        def simulate(full):
            def model(key, prompt, menu):
                if menu is None:
                    return "remember"
                if menu[0] in "XY":
                    stage, arm, i, f, r = key.split("/")
                    x = xs[int(i) * 2 + int(f)]
                    return (
                        b.target(x, int(r), x.layout)
                        if full or arm in "BC"
                        else menu[0]
                    )
                return "ACTIVE" if "lamp read FLASH" in prompt else "QUIET"

            return b.pilot(xs, model)

        result = simulate(False)
        self.assertEqual(result["totals"]["A"]["correct"], 72)
        self.assertTrue(all(result["primary"].values()))
        self.assertFalse(all(result["secondary"].values()))
        self.assertFalse(all(simulate(True)["primary"].values()))


class Evidence(unittest.TestCase):
    def test_record_validity(self):
        with TemporaryDirectory() as folder:
            path = Path(folder) / "log.jsonl"
            req = b.request("screen/solo/0/0/0", "ask", ["X", "Y"])
            row = dict(
                request=req,
                elapsed=4,
                raw='"X"',
                reason="stop",
                tokens=25,
                inputs=100,
                context=8192,
            )

            def replay(**kw):
                path.write_text(json.dumps(row | kw) + "\n")
                return b.Session(path, False).ask(req["key"], "ask", ["X", "Y"])

            self.assertEqual(replay(), "X")
            self.assertEqual(replay(reason="length"), "")
            self.assertEqual(replay(context=None), "")
            self.assertEqual(b.reason(row | {"context": None}), "runtime")
            self.assertEqual(replay(elapsed=900), "")
            self.assertEqual(replay(raw="X"), "")
            with self.assertRaises(ValueError):
                replay(context=4096)
            with self.assertRaises(ValueError):
                replay(request=req | dict(key="other"))
            self.assertEqual(b.parse("a" * 241, None), "")
            self.assertEqual(b.parse("   ", None), "")

    def test_replay(self):
        self.assertEqual(json.loads(b.render()), json.loads(b.RESULT.read_text()))
