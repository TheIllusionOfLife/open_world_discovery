import json
import unittest
import evidence_override as m


class Study(unittest.TestCase):
    def test_dev(self):
        groups = m.block(7, ("drum", "lyre", "flute"))
        self.assertEqual(len(groups), 6)
        for g in groups:
            for kind in ("weak", "strong"):
                rows = g[kind]
                self.assertEqual([sum(col) for col in zip(*rows)], [2] * 4)
                fit = {
                    name
                    for j, name in enumerate(g["fields"])
                    if all(r[j] == r[-1] for r in rows)
                }
                want = {g["active"], g["rival"]} if kind == "weak" else {g["active"]}
                self.assertEqual(fit, want)
            changed = [
                j
                for u, v in zip(g["weak"], g["strong"], strict=True)
                for j in range(4)
                if u[j] != v[j]
            ]
            self.assertEqual(changed, [g["fields"].index(g["rival"])] * 2)
            x, y = g["future"]
            self.assertEqual(x["base"], y["base"])
            self.assertEqual(
                [r[1:] for r in y["rows"]],
                [r[1:] for r in x["rows"][-1:] + x["rows"][:-1]],
            )
            self.assertNotEqual(*g["answers"])
            for menu, answer in zip(g["future"], g["answers"], strict=True):
                self.assertEqual(m.apply(menu, g["active"]), answer)
                self.assertNotEqual(m.apply(menu, g["rival"]), answer)
                self.assertEqual(m.apply(menu, ""), "")
                self.assertEqual(set(menu), {"fields", "base", "rows"})
        self.assertEqual(m.controls(groups)["reference"]["switches"], 6)
        self.assertEqual(m.controls(groups)["copy"]["switches"], 0)

    def test_hidden(self):
        groups = m.histories()
        for i, g in enumerate(groups):
            twin = next(
                x
                for x in groups
                if x["block"] == g["block"]
                and x["rival"] == g["active"]
                and x["active"] == g["rival"]
            )
            self.assertEqual(m.prompt(g, "weak_solo"), m.prompt(twin, "weak_solo"))
            self.assertEqual(m.prompt(g, "weak_true"), m.prompt(twin, "weak_wrong"))
            self.assertNotEqual(
                m.prompt(g, "strong_true"), m.prompt(twin, "strong_wrong")
            )
            self.assertEqual(g["future"], groups[(i // 6) * 6]["future"])
            for a in m.ARMS:
                text = m.prompt(g, a)
                self.assertTrue(
                    all(
                        x not in text.split()
                        for x in ("reed", "mist", "dune", a, "weak", "strong")
                    )
                )
                for row in g[a.split("_")[0]]:
                    self.assertIn(" ".join(map(str, row)), text)

    def test_budget(self):
        seen = []

        def ask(a, p, ls):
            self.assertEqual(ls, sorted(m.histories()[len(seen) // 6]["fields"]))
            seen.append((a, p))
            return ls[0]

        s = m.run(ask)["summary"]
        self.assertEqual(len(seen), 144)
        self.assertEqual(s["unique"], len({p for _, p in seen}))
        self.assertLessEqual(s["unique"], 108)
        for i in range(24):
            j = i % 6
            self.assertEqual(
                [a for a, _ in seen[6 * i : 6 * i + 6]], list(m.ARMS[j:] + m.ARMS[:j])
            )
        self.assertEqual(set(s["hits"].values()), {8})
        self.assertFalse(s["passed"])
        self.assertEqual(s["switches"], 0)

    def test_control(self):
        c = m.controls(m.histories())
        self.assertEqual(
            c["reference"]["hits"],
            dict(zip(m.ARMS, [12, 24, 0, 24, 24, 24], strict=True)),
        )
        self.assertEqual(c["reference"]["by_block"], [6, 6, 6, 6])
        self.assertEqual(c["reference"]["wlt"]["weak_wrong"], [0, 12, 12])
        self.assertTrue(c["reference"]["passed"])
        self.assertEqual(c["copy"]["hits"]["strong_wrong"], 0)
        self.assertEqual(c["ignore"]["switches"], 12)
        self.assertEqual(c["ignore"]["hits"]["weak_true"], 12)
        self.assertEqual(set(c["fixed"]["hits"].values()), {8})
        for k in ("ignore", "copy", "fixed"):
            self.assertFalse(c[k]["passed"])

    def test_control_missing(self):
        def sim(n):
            calls = []

            def ask(a, p, ls):
                calls.append(a)
                return "" if a == "weak_true" and calls.count(a) <= n else ls[0]

            return m.run(ask)["summary"]

        one = sim(1)
        self.assertEqual(one["invalid"]["weak_true"], 1)
        self.assertEqual(one["mixed"], 1)
        self.assertFalse(one["passed"])
        self.assertIsNone(sim(2)["passed"])
        s = m.run(lambda a, p, ls: ls[int(a == "weak_wrong")])["summary"]
        self.assertGreater(s["conflicts"], 0)
        self.assertIsNone(s["passed"])

    def test_rule(self):
        h = dict(zip(m.ARMS, [12, 18, 6, 20, 18, 18], strict=True))
        self.assertTrue(m.accept(h, [2, 2, 4, 4]))
        self.assertFalse(m.accept(h, [1, 3, 5, 5]))
        self.assertFalse(m.accept(h, [2, 2, 3, 4]))
        for k, v in (
            ("strong_wrong", 17),
            ("strong_true", 17),
            ("weak_true", 17),
            ("strong_solo", 21),
        ):
            self.assertFalse(m.accept(h | {k: v}, [6] * 4))

    def test_replay(self):
        self.assertEqual(
            m.render(), (m.ROOT / "evidence_override.json").read_text().strip()
        )

    def test_rule_contrasts(self):
        # Even a perfect implementation of selective reliance gets zero weak-wrong.
        data = json.loads(m.render())
        h = data["summary"]["hits"]
        ref = data["controls"]["reference"]
        self.assertTrue(m.accept(ref["hits"], ref["by_block"]))
        self.assertEqual(ref["hits"]["weak_wrong"], 0)
        # Either component suffices to reject on these observations.
        self.assertFalse(m.accept(h, ref["by_block"]))
        self.assertFalse(m.accept(ref["hits"], data["summary"]["by_block"]))
        for a, agree in (("weak_wrong", [23, 23]), ("strong_wrong", [23, 1])):
            counts = [
                sum(
                    m.baseline(g, a, strategy) == s[a]
                    for g, s in zip(data["histories"], data["states"], strict=True)
                )
                for strategy in ("copy", "reference")
            ]
            self.assertEqual(counts, agree)
