from collections import Counter
from itertools import product
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import prediction_value as v


class Value(unittest.TestCase):
    def test_independent_count_and_layouts(self):
        signatures = set()
        for stage, n in (("screen", 12), ("execution", 10), ("design", 24)):
            panels = v.panels(stage)
            self.assertEqual(len(panels), n)
            self.assertEqual(sum(p.switch for p in panels), n // 2)
            for p in panels:
                self.assertNotIn(p.rows, signatures)
                signatures.add(p.rows)
                for r in (0, 1):
                    rows = [a for a in p.rows if a[0] == r]
                    totals = Counter(a[3] for a in rows)
                    self.assertEqual(
                        sorted(totals.values()), [4, 4] if p.size == 8 else [2, 4, 4]
                    )
                    scores = [
                        max(
                            sum(a[3] == guess[a[j]] for a in rows)
                            for guess in product(totals, repeat=2)
                        )
                        for j in (1, 2)
                    ]
                    self.assertEqual(
                        sorted(scores), [6, 8] if p.balanced(r) == p.best(r) else [4, 6]
                    )
                    self.assertEqual(list(p.scores(r)), scores)
                    self.assertEqual(scores.index(max(scores)), p.best(r))
                    for k in v.layouts(stage):
                        view = v.view(p, r, k)
                        self.assertEqual(view.labels[view.best], v.code(p.best(r), k))
                        self.assertEqual(
                            view.labels[view.balanced], v.code(p.balanced(r), k)
                        )
                        self.assertEqual(
                            v.prompt(p, r, k, "procedure").replace(v.PROCEDURE, ""),
                            v.prompt(p, r, k, "solo"),
                        )
                        self.assertNotIn(
                            "Choose test " + view.labels[view.best],
                            v.prompt(p, r, k, "procedure"),
                        )
                        self.assertIn(
                            "Choose test " + view.labels[view.best],
                            v.prompt(p, r, k, "id"),
                        )
                self.assertEqual(p.switch, p.best(0) != p.best(1))

    def test_control_ties_and_thresholds(self):
        for size, optimal, fixed, pure in [(8, 7, 6.5, 6.5), (10, 7, 6.5, 6)]:
            for stage in ("screen", "design"):
                group = [p for p in v.panels(stage) if p.size == size]
                self.assertTrue(
                    all(
                        sum(p.balanced(r) == p.best(r) for p in group) * 2 == len(group)
                        for r in (0, 1)
                    )
                )
                m = v.design(group)
                self.assertEqual(
                    m["rates"],
                    dict(
                        optimal=optimal / size,
                        fixed=fixed / size,
                        balanced=6 / size,
                        skew=6 / size,
                        largest=6.5 / size,
                        purest=pure / size,
                        shortcut=optimal / size,
                    ),
                )
                self.assertTrue(m["pass"])

    def run_choices(self, policy):
        seen = set()

        def simulated(key, text, labels):
            self.assertNotIn(key, seen)
            seen.add(key)
            stage, arm, i, r, k = key.split("/")
            view = v.view(v.panels(stage)[int(i)], int(r), int(k))
            self.assertEqual(list(labels), list(view.labels))
            pick = policy(stage, arm, int(i), int(r), int(k), view)
            return "" if pick is None else labels[pick]

        result = v.study(simulated)
        self.assertEqual(len(seen), 416 if result["screen"]["pass"] else 96)
        return result

    def test_ceiling_and_realizable_positive(self):
        result = self.run_choices(lambda *args: args[-1].best)
        self.assertFalse(result["screen"]["pass"])
        self.assertEqual(result["screen"]["repairs"], {})
        self.assertNotIn("execution", result)
        self.assertEqual(result["outcome"], "negative")
        ok = self.run_choices(
            lambda s, a, i, r, k, w: w.balanced if a == "solo" else w.best
        )
        self.assertEqual(ok["screen"]["arms"]["solo"]["right"], 24)
        self.assertGreaterEqual(len(ok["screen"]["repairs"]), 6)
        self.assertTrue(ok["execution"]["pass"])
        self.assertEqual(ok["outcome"], "positive")

    def test_require_recurrence_full_board_coverage_and_validity(self):
        def run(case):
            def pick(s, a, i, r, k, w):
                if s == "execution":
                    return w.best ^ (
                        case == "fail ID" and a == "id" and i < 2 and not r and not k
                    )
                if a == "procedure":
                    return w.best ^ (case == "damage" and i == 2 and r == 1)
                if case == "invalid" and i == 0 and not r and not k:
                    return None
                return w.best ^ (
                    i < 4
                    and r == (0 if case == "one" else i % 2)
                    and (case != "once" or k == 0)
                )

            return self.run_choices(pick)

        self.assertEqual(run("ok")["outcome"], "positive")
        for case in ("one", "damage", "once", "fail ID"):
            self.assertEqual(run(case)["outcome"], "negative")
        bad = run("invalid")
        self.assertEqual(bad["outcome"], "inconclusive")
        self.assertEqual(len(bad["screen"]["repairs"]), 3)
        self.assertEqual(len(bad["screen"]["possible"]), 4)
        self.assertNotIn("execution", bad)

    def test_no_denominator_is_not_zero_conditional_repair(self):
        full = self.run_choices(lambda *args: args[-1].best)["diagnostic"]
        self.assertEqual(full["eligible"], [])
        self.assertIsNone(full["repair_given_error"])
        self.assertEqual(full["repaired_over_all"], 0)
        self.assertEqual(full["best_possible_gain"], 0)
        self.assertEqual(full["perfect_by_switch"]["solo"], [6, 6])
        fixed = self.run_choices(
            lambda s, a, i, r, k, w: w.best ^ (a == "solo" and i < 4 and r == i % 2)
        )["diagnostic"]
        self.assertEqual(fixed["eligible"], list(range(4)))
        self.assertEqual(fixed["repair_given_error"], 1)
        self.assertEqual(fixed["repaired_over_all"], 4 / 12)
        self.assertEqual(fixed["best_possible_gain"], 8)
        missing = self.run_choices(
            lambda s, a, i, r, k, w: None if i == 1 and a == "solo" else w.best
        )["diagnostic"]
        self.assertEqual(missing["eligible"], [])
        self.assertIsNone(missing["repair_given_error"])
        self.assertEqual(missing["best_possible_gain"], 4)

    def test_reusing_opposite_reading_preserves_each_arms_choices(self):
        def run(s, a, i, r, k, w):
            if a == "solo":
                return k % 2
            return w.best

        result = self.run_choices(run)
        d = result["diagnostic"]["reading_alignment"]
        self.assertEqual(d["procedure"]["switch"], dict(n=24, actual=24, swapped=0))
        self.assertEqual(d["procedure"]["stay"], dict(n=24, actual=24, swapped=24))
        for group in ("switch", "stay"):
            self.assertEqual(d["solo"][group]["actual"], d["solo"][group]["swapped"])
        for arm in ("solo", "procedure"):
            self.assertEqual(
                sum(c["actual"] for c in d[arm].values()),
                result["screen"]["arms"][arm]["right"],
            )

    def test_execution_eligibility_and_actual_request_trace(self):
        def ceiling(s, a, i, r, k, w):
            return w.best ^ (a == "procedure" and (i, r, k) == (2, 1, 7))

        d = self.run_choices(ceiling)["decision"]
        self.assertEqual(
            d["screen_tests"],
            dict(
                perfect=True, repaired=False, coverage=False, complete=True, gain=False
            ),
        )
        self.assertEqual(d["screen_calls"], 96)
        self.assertEqual(d["execution_calls"], 0)
        self.assertFalse(d["execution_eligible"])
        self.assertIsNone(d["execution_result"])
        self.assertEqual(d["reason"], "no recurrent unaided errors")
        for correct in (True, False):

            def qualified(s, a, i, r, k, w):
                return w.best ^ (a == "solo" or (s == "execution" and not correct))

            d = self.run_choices(qualified)["decision"]
            self.assertTrue(all(d["screen_tests"].values()))
            self.assertEqual(d["execution_calls"], 320)
            self.assertEqual(
                d["execution_result"], "positive" if correct else "negative"
            )
            self.assertTrue(d["execution_eligible"])

    def test_bad_live_prefix_stops_before_any_network_access(self):
        first = json.loads(v.LOG.read_text().splitlines()[0])
        with (
            TemporaryDirectory() as tmp,
            patch.object(
                v.b.h, "api", side_effect=AssertionError("network access")
            ) as api,
            patch.object(
                v.Session, "send", side_effect=AssertionError("unexpected request")
            ) as send,
        ):
            path = Path(tmp) / "prefix.jsonl"
            for mismatch in (
                dict(observed=[4096]),
                dict(after=4096),
                dict(samples=0),
                dict(samples=-1),
                dict(samples=0, observed=[], after=None),
            ):
                with self.subTest(mismatch=mismatch):
                    data = json.dumps(first | mismatch) + "\n"
                    path.write_text(data)
                    with self.assertRaisesRegex(ValueError, "context evidence"):
                        v.render(path, live=True)
                    api.assert_not_called()
                    send.assert_not_called()
                    self.assertEqual(path.read_text(), data)

    def test_offline_evidence_and_drift(self):
        self.assertEqual(
            v.render().strip(), v.LOG.with_suffix(".json").read_text().strip()
        )
        records = v.LOG.read_text().splitlines()
        self.assertIn(len(records), (96, 416))
        first = json.loads(records[0])
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "choices.jsonl"
            for entries in (
                records[:-1],
                records + [records[-1]],
                [json.dumps(first | {"context": 4096})] + records[1:],
            ):
                path.write_text("\n".join(entries) + "\n")
                with self.assertRaises(ValueError):
                    v.render(path)
