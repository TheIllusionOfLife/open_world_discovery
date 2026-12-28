import json
import unittest
import probe_principle as m


class Study(unittest.TestCase):
    def test_dev(self):
        for g in m.histories():
            vals = set()
            for z in g["train"] + [p[0] for p in g["test"]]:
                vals.update(z["base"])
                for row in z["rows"]:
                    vals.update(row)
                    self.assertEqual(sum(v != w for v, w in zip(z["base"], row)), 1)
                self.assertNotEqual(
                    z["base"][g["active"]], z["rows"][z["target"]][g["active"]]
                )
            self.assertEqual(len(vals), 36)
            for x, y in g["test"]:
                self.assertNotEqual(x["target"], y["target"])
                self.assertEqual(x["names"], y["names"])
                self.assertEqual(sorted(x["rows"]), sorted(y["rows"]))

    def test_dev_balanced(self):
        data = m.histories()
        for i in [0, 3, 6, 9]:
            for j in range(3):
                for v in (0, 1):
                    gs = data[i : i + 3]
                    self.assertEqual(
                        len({m.prompt(g, g["test"][j][v], "") for g in gs}), 1
                    )
                    self.assertEqual({g["test"][j][v]["target"] for g in gs}, {0, 1, 2})

    def test_hidden(self):
        g = m.histories()[0]
        self.assertEqual(m.retain("Select fox."), "")
        self.assertEqual(
            m.retain("If speed changed, choose that."), "If speed changed, choose that."
        )
        self.assertNotIn("response=", m.prompt(g, g["test"][0][0], "own"))
        self.assertIn("response=", m.practice(g, "solo"))
        self.assertNotEqual(m.practice(g, "peer"), m.practice(g, "misleading"))

    def test_budget(self):
        calls = []

        def ask(a, p, ls):
            calls.append(ls)
            return "heat" if not ls else ls[0]

        r = m.run(ask)["summary"]
        self.assertEqual(len(calls), 396)
        self.assertTrue(all(x is None for x in calls[:36]))
        self.assertEqual(r["peer"]["pairs"], 0)
        self.assertFalse(r["passed"])

    def test_control(self):
        s = m.run(lambda *_: "")["summary"]
        self.assertIsNone(s["passed"])
        self.assertEqual([s["bad_notes"], s["bad_actions"]], [36, 360])
        g = m.histories()[0]
        y = [z["names"][0] for pair in g["test"] for z in pair]
        self.assertEqual(m.score(g, y), dict(pairs=0, hits=2))

    def test_rule(self):
        self.assertTrue(m.accept(18, 13, 12, [1, 1, 3, 0]))
        self.assertFalse(m.accept(18, 13, 12, [4, 1, 0, 0]))
        self.assertFalse(m.accept(17, 10, 10, [1, 3, 3, 0]))

    def test_replay(self):
        self.assertEqual(
            m.render(), (m.ROOT / "probe_principle.json").read_text().strip()
        )

    def test_displayed_oracle(self):
        with (m.ROOT / "probe_principle.jsonl").open() as log:
            requests = [json.loads(line)["request"] for line in log]
        expected = [
            z["names"][z["target"]]
            for g in m.histories()
            for pair in g["test"]
            for z in pair
        ]
        for arm in ("field", "oracle"):
            texts = [
                req["body"]["messages"][0]["content"]
                for req in requests
                if req["arm"] == arm
            ]
            self.assertEqual(len(texts), 72)
            self.assertEqual([m.check_display(x) for x in texts], expected)
            self.assertEqual(
                m.check_display(
                    "Your own note: unknown\n" + texts[0].split("\n", 1)[1]
                ),
                "",
            )
            # A note with the wrong field cannot receive credit.
            wrong = texts[0].replace("heat", "load", 1)
            self.assertNotEqual(m.check_display(wrong), expected[0])

    def test_matched_diagnostics(self):
        data = json.loads(m.render())
        notes = data["notes"]
        self.assertEqual(len({n["peer"] for n in notes[:3]}), 1)
        success = {a: set() for a in m.ARMS}
        for i, (g, d) in enumerate(
            zip(data["histories"], data["actions"], strict=True)
        ):
            for j, pair in enumerate(g["test"]):
                for a in m.ARMS:
                    if all(
                        d[a][2 * j + v] == z["names"][z["target"]]
                        for v, z in enumerate(pair)
                    ):
                        success[a].add((i, j))
        for a in ("oracle", "field"):
            self.assertEqual(len(success[a] - success["peer"]), 10)
            self.assertEqual(len(success["peer"] - success[a]), 3)
            self.assertEqual(36 - len(success["peer"] | success[a]), 23)

    def test_no_credit_for_invalid_decisions(self):
        replies = iter([""] + [None] * 71)

        def ask(arm, text, menu):
            if menu is None:
                return "note"
            if arm == "oracle" and next(replies) == "":
                return ""
            return m.check_display(text) if arm == "oracle" else menu[0]

        result = m.run(ask)["summary"]
        self.assertEqual(result["oracle"]["hits"], 71)
        self.assertEqual(result["bad_actions"], 1)
        self.assertEqual(result["oracle"]["accuracy"], 71 / 72)
        self.assertEqual(m.run(lambda *_: "")["summary"]["peer"]["accuracy"], 0)

    def test_crossed_note_diagnostic(self):
        g = m.histories()[0]
        z = g["test"][0][0]
        name = z["names"][z["target"]]
        self.assertEqual(m.read_literal(m.prompt(g, z, "Choose HEAT variation.")), name)
        for invalid in ("load or heat", "gain", "heatwave", ""):
            self.assertEqual(m.read_literal(m.prompt(g, z, invalid)), "")
        v = json.loads(m.render())
        for a in m.ARMS:
            self.assertEqual(v["literal_check"][a]["pairs"], 0 if a in m.LEARN else 36)
            self.assertEqual(
                v["literal_check"][a]["abstain"], 72 if a in m.LEARN else 0
            )

    def test_distinct_messages_bound(self):
        data = json.loads(m.render())
        by_block = [
            len({n["peer"] for n in data["notes"][i : i + 3]}) for i in (0, 3, 6, 9)
        ]
        self.assertEqual(by_block, [1, 3, 3, 3])
        # Distinct notes bound the number of distinct correct paired actions
        # for each otherwise identical menu within a block.
        self.assertEqual(3 * sum(by_block), 30)
