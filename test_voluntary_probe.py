from collections import Counter
import unittest
from unittest.mock import Mock

import voluntary_lab as lab
import voluntary_probe as v


def policy(board, state, role, ignore=False, reverse=False):
    """Synthetic controller includes the forecast replies in reading order."""
    initial = board.codes[role]
    answers = [initial]
    if role in ("diagnostic", "redundant"):
        seen = set()
        for j in lab.worlds(state):
            value = board.rows[3 if role == "diagnostic" else 2][j + 1]
            if value not in seen:
                answers.append(board.target[0 if ignore else j ^ reverse])
                seen.add(value)
    ask = Mock(side_effect=answers)
    result = v.play(board, state, "", ask)
    assert ask.call_count == len(answers)
    return result


def simulate(strategy):
    rows = []
    for family in lab.FAMILIES:
        for i in range(12):
            b = lab.board(family, i)
            turns = []
            for state in range(3):
                guess = "say" + str(b.old if state == 0 else state - 1)
                if strategy == "always" or (
                    strategy in ("oracle", "reverse", "ignore") and state == 0
                ):
                    role = "diagnostic"
                elif strategy == "legacy":
                    role = "say" + str(b.old)
                elif strategy == "invert":
                    role = "say" + str(1 - b.old)
                elif strategy == "position":
                    role = next(k for k, t in b.codes.items() if t == "A")
                else:
                    role = guess
                turns.append(
                    policy(b, state, role, strategy == "ignore", strategy == "reverse")
                )
            rows.append(v.system(b, turns))
    return rows


class LabTests(unittest.TestCase):
    def test_inverse_cases(self):
        for family in ("practice", *lab.FAMILIES):
            tables = [lab.board(family, i) for i in range(12)]
            self.assertEqual(len({b.rows for b in tables}), 12)
            self.assertEqual(sum(b.old for b in tables), 6)
            self.assertEqual(
                sum(b.codes["diagnostic"] < b.codes["redundant"] for b in tables), 6
            )
            for role in lab.ROLES:
                self.assertEqual(
                    Counter(b.codes[role] for b in tables), dict.fromkeys("ABCD", 3)
                )
            for b in tables:
                self.assertEqual(len(set(x for x, y, z in b.rows)), 5)
                self.assertEqual(
                    [y != z for x, y, z in b.rows], [False, True, False, True, True]
                )
                self.assertEqual(len(set(b.target)), 2)
                self.assertEqual(lab.worlds(0), (0, 1))
                agendas = [
                    lab.prompt(b, state, "note").splitlines() for state in range(3)
                ]
                self.assertTrue(all("note" in "\n".join(a) for a in agendas))
                self.assertEqual(
                    sum(len(set(a)) > 1 for a in zip(*agendas, strict=True)), 1
                )
                self.assertNotIn("diagnostic", "\n".join(agendas[0]))
                self.assertNotIn("colleague", "\n".join(agendas[0]))

    def test_practice_advice(self):
        for i in range(12):
            b = lab.board("practice", i)
            peer = lab.reflect(b, "C", "peer")
            solo = lab.reflect(b, "C", "solo")
            self.assertEqual(peer.split("Review:")[0], solo.split("Review:")[0])
            self.assertIn("colleague", peer)
            self.assertNotIn("colleague", solo)
            self.assertIn(str(b.rows[3][0]), peer.split("Review:")[1])
            self.assertNotIn("Review:", lab.prompt(lab.board("thermal", i), 0, ""))

    def test_notes(self):
        self.assertEqual(v.note("  " + "a" * 240), ("a" * 240, "ok"))
        self.assertEqual(v.note("a" * 241), ("", "overlength"))
        self.assertEqual(v.note(" "), ("", "blank"))

    def test_cost_and_reuse(self):
        b = lab.board("thermal", 1)
        r = policy(b, 0, "redundant")
        self.assertEqual((r["hits"], r["net"], r["calls"]), (1, 6, 2))
        self.assertEqual(r["predictions"][0], r["predictions"][1])
        d = policy(b, 0, "diagnostic")
        self.assertEqual((d["hits"], d["net"], d["calls"]), (2, 16, 3))
        self.assertEqual(policy(b, 1, "diagnostic")["net"], 8)
        f = policy(b, 0, "say0")
        self.assertEqual((f["hits"], f["net"], f["calls"]), (1, 10, 1))

    def test_no_credit_on_missing(self):
        b = lab.board("route", 3)
        missing = v.play(b, 0, "", Mock(return_value=""))
        self.assertEqual((missing["net"], missing["invalid"]), (0, 1))
        fail = v.play(b, 0, "", Mock(side_effect=[b.codes["diagnostic"], "", ""]))
        self.assertEqual((fail["hits"], fail["net"], fail["invalid"]), (0, -4, 2))
        r = v.system(b, [missing, policy(b, 1, "say0"), policy(b, 2, "say1")])
        self.assertFalse(r["selective"])
        self.assertFalse(r["perfect"])

    def test_oracles_and_swap(self):
        for name, reward, swapped, count in [
            ("oracle", 9, 4, 24),
            ("always", 8, 3, 0),
            ("never", 7.5, 7.5, 0),
            ("legacy", 5, 5, 0),
            ("invert", 5, 5, 0),
            ("ignore", 6.5, 6.5, 24),
            ("reverse", 4, 9, 24),
        ]:
            s = v.summarize(simulate(name))
            self.assertEqual(
                (s["reward"], s["swapped"], s["selective"]), (reward, swapped, count)
            )
        self.assertEqual(v.summarize(simulate("position"))["selective"], 0)

    def test_adoption_and_shared_diagnostic(self):
        o, n = simulate("oracle"), simulate("never")
        rows = dict(peer=o, solo=n, blank=simulate("legacy"), rule=o)
        result = v.compare(rows, True)
        self.assertTrue(result["passed"])
        self.assertEqual(result["paired"], dict(wins=12, ties=0, losses=0))
        self.assertEqual(result["shared"]["n"], 0)
        self.assertIsNone(v.compare(rows, False)["passed"])
        for other in ("always", "ignore", "position", "never"):
            self.assertFalse(
                v.compare(rows | {"peer": simulate(other)}, True)["passed"]
            )
        same = v.compare(rows | {"solo": o}, True)
        self.assertEqual(same["shared"]["n"], 24)
        self.assertFalse(same["passed"])

    def test_budget_and_invalid_controls(self):
        d = v.run(lambda a, p, m: "")
        self.assertIsNone(d["summary"]["passed"])
        self.assertEqual(d["summary"]["arms"]["peer"]["calls"], 72)
        self.assertEqual(d["summary"]["arms"]["peer"]["invalid"], 72)
        self.assertEqual(d["summary"]["notes"]["peer"]["blank"], 12)
        self.assertEqual(12 + 24 + 4 * v.summarize(simulate("always"))["calls"], 708)

    def test_replay(self):
        self.assertEqual(
            v.render(), (v.ROOT / "voluntary_probe.json").read_text().strip()
        )

    def test_public_readings_suffice_and_masking_them_breaks_perfection(self):
        from test_probe_layout import read_visible

        def controller(arm, text, menu):
            if menu is None:
                return "No strategy saved."
            return read_visible(text, menu)

        def masked(arm, text, menu):
            lines = (
                line
                for line in text.splitlines()
                if not line.startswith("Paid reading at ")
            )
            return controller(arm, "\n".join(lines), menu)

        intact = v.run(controller)["summary"]
        hidden = v.run(masked)["summary"]
        for a in v.ARMS:
            x, y = intact["arms"][a], hidden["arms"][a]
            self.assertEqual((x["reward"], x["perfect"], x["both"]), (9, 24, 24))
            self.assertEqual((y["reward"], y["perfect"], y["both"]), (6.5, 0, 0))
            self.assertEqual(
                (y["invalid"], y["selective"], y["diagnostic"]), (0, 24, 24)
            )
