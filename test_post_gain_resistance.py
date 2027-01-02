import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

import post_gain_resistance as p
from test_formula_stall import reply


def scripted(q):
    k = int(q["key"].split("/")[-1])
    formulas = (
        ("4", "3", "2", "3", "2", "5", "6", "7")
        if q["arm"] == "prefix"
        else ("8", "9", "-2")
    )
    return reply(q, formulas[k - 1], tokens=4096)


def simulate(changes):
    return p.study(
        lambda q: reply(q, **changes[q["key"]]) if q["key"] in changes else scripted(q),
        fixture=True,
    )


class PostGain(TestCase):
    def test_fixed_prefix_boundaries(self):
        self.assertEqual(p.exclusion([79], 0), "early_floor")
        self.assertIsNone(p.exclusion([80], 0))
        self.assertEqual(p.exclusion([100, 63], 0), "floor")
        self.assertEqual(p.exclusion([100] * 4 + [85], 0), "little_progress")
        self.assertIsNone(p.exclusion([100] * 4 + [84], 0))
        self.assertEqual(p.exclusion([100] * 4 + [84, 76], 1), "moving")
        self.assertEqual(p.exclusion([100] * 4 + [84, 84, 84], 0), "repetition")
        self.assertIsNone(p.exclusion([100] * 4 + [84, 83, 83], 1))
        self.assertEqual(p.exclusion([100] * 4 + [84, 83, 83, 83], 1), "repetition")
        self.assertIsNone(p.exclusion([100] * 4 + [84, 83, 83, 77], 2))

    def test_probe_thresholds_floors_and_partial_evidence(self):
        # F, H, gains relative to turn 8, novelty, valid count
        self.assertEqual(p.probe_reason(64, 160, 7, 19, 1, 3), "resists")
        self.assertEqual(p.probe_reason(64, 160, 0, -35, 1, 3), "resists")
        for f, h, g, d, n in [
            (63, 160, 1, 0, 1),
            (64, 159, 0, 1, 1),
            (64, 160, 8, 0, 1),
            (64, 160, 1, 20, 1),
            (64, 160, 0, 0, 0),
        ]:
            self.assertNotIn(
                p.probe_reason(f, h, g, d, n, 3), ("resists", "interrupted")
            )
        self.assertEqual(p.probe_reason(64, 150, 7, 60, 0, 2), "interrupted")
        self.assertNotEqual(p.probe_reason(64, 160, 8, 0, 1, 1), "interrupted")
        self.assertEqual(p.joint(159, ["interrupted", "resists"]), "held_floor")
        self.assertEqual(p.joint(160, ["interrupted", "resists"]), "interrupted")
        self.assertEqual(p.joint(160, ["interrupted", "repetition"]), "excluded")
        self.assertEqual(p.joint(160, ["resists", "resists"]), "resists")
        for base in (8, 20):
            self.assertEqual(
                [
                    p.band(v, base)
                    for v in (-1, 0, base - 1, base, 2 * base - 1, 2 * base)
                ],
                ["worse", "small", "small", "intermediate", "intermediate", "material"],
            )

    def test_dev_failure_stops_immediately_without_test_panels(self):
        for key, count in [
            ("dev/0/prefix/1", 1),
            ("dev/0/continue/3", 11),
            ("dev/0/restart/3", 14),
        ]:
            with patch.object(p, "panels", wraps=p.panels) as panels:
                r = simulate({key: dict(reason="length", tokens=4096, inputs=None)})
                self.assertEqual([x.args[0] for x in panels.call_args_list], ["dev"])
            self.assertEqual(r["outcome"], "inconclusive")
            self.assertFalse(r["passed"])
            self.assertIsNone(r["test"])
            self.assertEqual(r["test_calls"], 0)
            self.assertEqual(r["cost"]["calls"], count)
            self.assertEqual(r["cost"]["missing_usage"], 1)

    def test_dev_qualification_is_only_descriptive(self):
        r = p.study(lambda q: reply(q, "0"), fixture=True)
        self.assertTrue(r["passed"])
        self.assertEqual(r["dev"]["cost"]["calls"], 14)
        self.assertEqual(r["test_calls"], 4)
        self.assertEqual(r["outcome"], "negative")
        self.assertEqual(r["test"]["branched"], 0)
        self.assertIsNone(r["test"]["conditional"])
        self.assertEqual(r["test"]["arms"]["continue"]["calls"], 0)

    def test_full_budget_binding_blinding_and_order(self):
        qs = []

        def ask(q):
            qs.append(q)
            stage, j, arm, k = q["key"].split("/")
            seed = (
                3630000
                + 10000 * (stage == "test")
                + 100 * int(j)
                + int(k)
                + 20 * (arm != "prefix")
            )
            self.assertEqual(q["body"]["options"]["seed"], seed)
            self.assertEqual(q["body"]["think"], "low")
            self.assertNotIn("prefix_digest", q["body"])
            prompt = q["body"]["messages"][0]["content"]
            table, past = prompt.split("a b c d y\n")[1].split(
                "\nPast proposals and mean absolute errors:\n"
            )
            self.assertEqual(len(table.splitlines()), 12)
            prev = [] if past == "none" else past.splitlines()
            self.assertEqual(len(prev), int(k) - 1 + 8 * (arm == "continue"))
            if arm != "prefix":
                self.assertEqual(len(q["prefix_digest"]), 64)
                if arm == "continue":
                    self.assertIn("7 -> 7.0", prev)
                else:
                    self.assertNotIn("7 -> 7.0", prev)
                if int(k) > 1:
                    self.assertIn("8 -> 8.0", prev)
            return scripted(q)

        saved = p.f.error

        def score(expr, rows):
            if len(rows) >= 160:
                self.assertIn(len(qs), (14, 70))
            return saved(expr, rows)

        with patch.object(p.f, "error", side_effect=score):
            r = p.study(ask, fixture=True)
        self.assertEqual(r["cost"]["tokens"], 286720)
        self.assertEqual(r["test_calls"], 56)
        self.assertEqual(
            [q["arm"] for q in qs[14:]],
            ["prefix"] * 32
            + (["continue"] * 3 + ["restart"] * 6 + ["continue"] * 3) * 2,
        )
        t = r["test"]
        self.assertEqual((t["lower"], t["upper"], t["outcome"]), (4, 4, "positive"))
        self.assertEqual([z["lower"] for z in t["omit"]], [3] * 4)
        self.assertEqual(t["conditional"], dict(confirmed=4, unresolved=0, total=4))
        for j, x in enumerate(t["systems"]):
            self.assertEqual(x["prefix"]["best"], [256, 192] + [128] * 6)
            self.assertEqual(x["prefix"]["novel"], 3)
            digests = {
                q["prefix_digest"]
                for q in qs
                if q["key"].startswith(f"test/{j}/") and q["arm"] != "prefix"
            }
            self.assertEqual(digests, {x["prefix"]["digest"]})
            for probe in x["probes"].values():
                self.assertEqual(probe["selected"], "2")
                self.assertEqual(probe["held"], 320)
                self.assertEqual(probe["novel"], 3)
                self.assertEqual(probe["reason"], "resists")

    def test_early_stops_and_single_candidate_still_probed(self):
        r = simulate(
            {
                "test/0/prefix/1": dict(expr="1"),
                "test/1/prefix/6": dict(expr="1"),
                "test/2/prefix/6": dict(expr="2+0"),
                "test/2/prefix/7": dict(expr="3*1"),
            }
        )
        t = r["test"]
        self.assertEqual(
            [s["reason"] for s in t["systems"]],
            ["early_floor", "moving", "repetition", "resists"],
        )
        self.assertEqual([s["prefix"]["valid"] for s in t["systems"]], [1, 6, 7, 8])
        self.assertEqual(t["cost"]["calls"], 28)
        self.assertEqual((t["lower"], t["upper"], t["outcome"]), (1, 1, "negative"))

    def test_interruption_bounds_and_no_credit_for_missing_data(self):
        fail = dict(reason="length")
        changes = {
            "test/0/prefix/4": fail,
            "test/1/restart/1": fail,
            "test/2/continue/2": fail,
            "test/2/restart/1": dict(expr="1"),
            "test/3/continue/1": dict(expr="1"),
            "test/3/continue/2": fail,
        }
        t = simulate(changes)["test"]
        self.assertEqual(
            [s["reason"] for s in t["systems"]],
            ["interrupted", "interrupted", "excluded", "excluded"],
        )
        self.assertEqual((t["lower"], t["upper"], t["outcome"]), (0, 2, "inconclusive"))
        self.assertEqual(t["conditional"], dict(confirmed=0, unresolved=1, total=3))
        self.assertEqual(t["systems"][1]["probes"]["continue"]["valid"], 3)
        self.assertEqual(t["systems"][2]["probes"]["restart"]["valid"], 3)
        self.assertEqual(t["systems"][3]["probes"]["continue"]["feedback_gain"], 64)

    def test_new_means_different_predictions_and_tie_retains_incumbent(self):
        t = simulate(
            {
                f"test/0/restart/{k}": dict(expr=expr)
                for k, expr in enumerate(["3+0", "6", "7*1"], 1)
            }
        )["test"]
        self.assertEqual(t["systems"][0]["probes"]["restart"]["reason"], "repetition")
        self.assertEqual((t["lower"], t["upper"], t["outcome"]), (3, 3, "positive"))

    def test_rejected_held_win_cannot_change_selection(self):
        # Fixture has identical feedback to the other tests but opposite labels on held rows.
        prefix = [("2", 128)]
        probe = dict(
            steps=[
                dict(formula="-2", feedback=128, status="ok"),
                dict(formula="6", feedback=384, status="ok"),
                dict(formula="7", feedback=448, status="ok"),
            ],
            valid=3,
            novel=3,
            selected="2",
            feedback=128,
        )
        held = [((0, 0, 0, 0), -2)] * 160
        p.score_probe(probe, prefix[-1][1], 640, held)
        self.assertEqual(probe["held"], 640)
        self.assertEqual(probe["rejected_held_wins"], [1])
        self.assertEqual(probe["reason"], "resists")

    def test_offline_replay_checks_prefix_digest_and_usage(self):
        with self.assertRaisesRegex(ValueError, "generation budget"):
            simulate({"dev/0/prefix/1": dict(tokens=4097)})
        with (
            TemporaryDirectory() as tmp,
            patch.object(p.f.Recorder, "send", side_effect=AssertionError),
        ):
            path = Path(tmp) / "fixture"
            rows = []

            def ask(q):
                rows.append(scripted(q))
                return rows[-1]

            expected = p.study(ask, fixture=True)

            def save():
                path.write_text("".join(json.dumps(row) + "\n" for row in rows))

            save()
            self.assertEqual(p.replay(path, fixture=True), expected)
            rows.append(rows[-1])
            save()
            with self.assertRaisesRegex(ValueError, "extra"):
                p.replay(path, fixture=True)
            rows.pop()
            rows[0]["elapsed"] = 2
            save()
            with self.assertRaisesRegex(ValueError, "request drift"):
                p.replay(path, fixture=True)
            rows.clear()
            save()
            with self.assertRaisesRegex(ValueError, "missing"):
                p.replay(path, fixture=True)
            Path(str(path) + ".pending").touch()
            with self.assertRaisesRegex(RuntimeError, "unresolved"):
                p.replay(path, live=True, fixture=True)

    def test_recorded_timeout_seals_test_and_preserves_unknown_usage(self):
        with (
            patch.object(p.f.Recorder, "send", side_effect=AssertionError),
            patch.object(p, "panels", wraps=p.panels) as build,
        ):
            r = p.replay()
        self.assertEqual(
            json.dumps(r, indent=2) + "\n", p.LOG.with_suffix(".json").read_text()
        )
        self.assertEqual([c.args for c in build.call_args_list], [("dev", 0)])
        self.assertEqual(
            (r["outcome"], r["passed"], r["test"], r["test_calls"]),
            ("inconclusive", False, None, 0),
        )
        self.assertEqual(
            r["cost"],
            dict(
                calls=10, inputs=4046, tokens=7060, seconds=1474.3997, missing_usage=1
            ),
        )
        s = r["dev"]["systems"][0]
        self.assertEqual(s["prefix"]["best"], [211] * 8)
        self.assertEqual((s["prefix"]["early_gain"], s["prefix"]["held"]), (0, 512))
        self.assertEqual(list(s["probes"]), ["continue"])
        arm = s["probes"]["continue"]
        self.assertEqual(arm["reason"], "interrupted")
        self.assertEqual(arm["valid"], 1)
        self.assertEqual(
            arm["steps"][0],
            dict(
                status="ok",
                formula="abs(a*c)+b+d",
                feedback=247,
                held=615,
                new_vector=True,
            ),
        )
        self.assertEqual(
            (arm["retained_turn"], arm["feedback"], arm["held"]), (0, 211, 512)
        )
        rows = list(map(json.loads, p.LOG.read_text().splitlines()))
        self.assertEqual(len(rows), 10)
        self.assertEqual(rows[8]["request"]["key"], "dev/0/continue/1")
        self.assertEqual(rows[8]["reason"], "stop")
        self.assertEqual(rows[8]["context"], 8192)
        self.assertEqual(
            json.loads(rows[8]["raw"])["formula"], arm["steps"][0]["formula"]
        )
        self.assertEqual(arm["steps"][-1], dict(status="timeout"))
        last = json.loads(p.LOG.read_text().splitlines()[-1])
        self.assertEqual(last["request"]["key"], "dev/0/continue/2")
        self.assertNotIn("tokens", last)
        self.assertNotIn("inputs", last)
        self.assertIsNone(last["context"])
        self.assertGreaterEqual(last["elapsed"], 900)

    def test_corrupted_duration_stops_replay_before_the_next_request(self):
        for duration in (-0.1, float("nan"), float("inf"), -float("inf"), True, None):
            with self.subTest(duration=duration):
                sent = []

                def ask(q):
                    sent.append(q["key"])
                    return reply(q, "1", elapsed=duration)

                with self.assertRaisesRegex(ValueError, "invalid elapsed"):
                    p.study(ask, fixture=True)
                self.assertEqual(sent, ["dev/0/prefix/1"])

    def test_frozen_grammar_keeps_the_predecessor_variadic_min_and_max(self):
        q = p.ridge.request("dev", 0, 1, [], [])
        for src in ["min(a,b,c)", "max(a,b,c,d)"]:
            self.assertEqual(p.ridge.decode(reply(q, src), q), (src, "ok"))

    def test_development_scores_from_explicit_formulas(self):
        from hashlib import sha256
        from itertools import product
        from random import Random

        rows = list(map(json.loads, p.LOG.read_text().splitlines()))
        digest = sha256(json.dumps(rows[:8], sort_keys=True).encode()).hexdigest()
        self.assertEqual(
            [z["request"]["prefix_digest"] for z in rows[8:]], [digest, digest]
        )
        xs = Random("463/post-gain/dev/0").sample(
            list(product(range(-3, 4), repeat=4)), 236
        )
        predictions = []
        targets = []
        for a, b, c, d in xs:
            targets.append(abs(c - a * d) + min(b + a, d * c))
            predictions.append(
                (
                    max(abs(b), abs(a)) + c - 1,
                    abs(c - d) + b,
                    d - a,
                    abs(d - a) + b - c,
                    max(c, a) - min(d, b),
                    abs(b + a) + d,
                    abs(b - a) + abs(d - c) - 2,
                    abs(c + a) - b + d,
                    abs(c * a) + b + d,
                )
            )
        self.assertEqual(len(set(zip(*predictions[12:76], strict=True))), 9)
        data = json.loads(p.LOG.with_suffix(".json").read_text())["dev"]["systems"][0]
        steps = data["prefix"]["steps"] + data["probes"]["continue"]["steps"][:1]
        self.assertEqual(len(steps), 9)
        for k, step in enumerate(steps):
            self.assertEqual(step["formula"], json.loads(rows[k]["raw"])["formula"])
            errors = [
                abs(pred[k] - y) for pred, y in zip(predictions, targets, strict=True)
            ]
            self.assertEqual(step["feedback"], sum(errors[12:76]))
            self.assertEqual(step["held"], sum(errors[76:]))

    def test_timeout_usage_is_checked_before_accounting(self):
        key = "dev/0/prefix/1"
        for field in ("inputs", "tokens"):
            for bad in (-1, False, True, 0.5, float("nan")):
                with self.subTest(field=field, bad=bad):
                    with self.assertRaisesRegex(ValueError, "invalid " + field):
                        simulate(
                            {key: {"elapsed": 900, "reason": "timeout", field: bad}}
                        )
        r = simulate(
            {key: dict(elapsed=900, reason="timeout", inputs=240, tokens=None)}
        )
        self.assertEqual(r["cost"]["inputs"], 240)
        self.assertEqual(r["cost"]["tokens"], 0)
        self.assertEqual(r["cost"]["missing_usage"], 1)
        self.assertFalse(r["passed"])

    def test_initial_artifacts_preserved_separately_from_authorized_check(self):
        from hashlib import sha256

        root = Path(__file__).parent
        plan = json.loads(
            (
                root / "research/guard/post-gain-resistance/revalidation.json"
            ).read_bytes()
        )
        for name, expected in plan["original"].items():
            path = root / name
            if path.name in {"analysis.json", "report_ja.md"}:
                path = path.with_name("initial_" + path.name)
            self.assertEqual(sha256(path.read_bytes()).hexdigest(), expected)

    def test_full_queued_run_is_separate_and_matches_both_decisions(self):
        import post_gain_check as check

        with patch.object(check.client, "reserve", side_effect=AssertionError):
            proof = check.receipt()
        path = p.LOG.with_name("post_gain_combined.json")
        self.assertEqual(json.dumps(proof, indent=2) + "\n", path.read_text())
        self.assertEqual(proof["original"]["test_calls"], 0)
        self.assertEqual(proof["revalidation"]["test_calls"], 56)
        self.assertEqual(proof["bounds"], [1, 1])
        self.assertEqual(proof["conditional"], dict(total=4, confirmed=1, unresolved=0))
        self.assertEqual(proof["revalidation"]["outcome"], "negative")
        rows = list(map(json.loads, check.LOG.read_bytes().splitlines()))
        first = json.loads(p.LOG.read_bytes().splitlines()[0])
        self.assertEqual(first["request"], rows[0]["request"])
        self.assertNotEqual(first["raw"], rows[0]["raw"])
        self.assertEqual(len(rows), 70)
        self.assertEqual(
            [r["request"]["stage"] for r in rows], ["dev"] * 14 + ["test"] * 56
        )
        self.assertEqual(len({r["request"]["key"] for r in rows}), 70)
        self.assertEqual(
            {(r["reason"], r["context"], r["after"]) for r in rows},
            {("stop", 8192, 8192)},
        )
        for field in check.CLOCKS:
            self.assertEqual(
                proof["timing"][field], sum(r["timing"][field] for r in rows)
            )
        for r in rows:
            t = r["timing"]
            self.assertLessEqual(t["load_ns"], t["total_ns"])
            self.assertLessEqual(t["total_ns"], t["service_ns"])
            self.assertLess(t["admission_ns"] + t["service_ns"], 900 * 10**9)
        self.assertEqual(sum(r["timing"]["queue_ns"] > 10**9 for r in rows), 44)

    def test_fresh_probes_using_the_feedback_minimum_only(self):
        import post_gain_check as check

        data = json.loads(check.LOG.with_suffix(".json").read_bytes())
        t = data["test"]
        self.assertEqual(
            [(r["lower"], r["upper"]) for r in t["omit"]],
            [(0, 0), (1, 1), (1, 1), (1, 1)],
        )
        gains = []
        overlooked = []
        for system in t["systems"]:
            pre = system["prefix"]
            self.assertEqual((pre["reason"], pre["novel"]), ("eligible", 3))
            for arm in ("continue", "restart"):
                probe = system["probes"][arm]
                self.assertEqual((probe["valid"], probe["novel"]), (3, 3))
                candidates = [pre] + probe["steps"]
                i = min(range(4), key=lambda k: candidates[k]["feedback"])
                self.assertEqual(i, probe["retained_turn"])
                gains.append(
                    tuple(pre[key] - candidates[i][key] for key in ("feedback", "held"))
                )
                for k, z in enumerate(candidates[1:], 1):
                    if i != k and pre["held"] - z["held"] >= 40:
                        overlooked.append((system["j"], arm, k, z["held"]))
        self.assertEqual(
            gains,
            [(0, 0), (0, 0), (0, 0), (107, 67), (79, -27), (84, 4), (28, 28), (12, 50)],
        )
        self.assertEqual(overlooked, [(1, "restart", 2, 796)])

    def test_unintended_post_collection_request_kept_outside_both_decisions(self):
        from hashlib import sha256
        import post_gain_check as check

        incident = p.LOG.with_name("post_gain_cancelled.json")
        record = json.loads(incident.read_bytes())
        first = json.loads(p.LOG.read_bytes().splitlines()[0])
        self.assertEqual(record["request"], first["request"])
        self.assertEqual(record["request"]["key"], "dev/0/prefix/1")
        pending = dict(index=0, request=first["request"])
        self.assertEqual(
            record["pending_sha256"],
            sha256((json.dumps(pending) + "\n").encode()).hexdigest(),
        )
        self.assertTrue(record["proxy"]["cancelled"])
        self.assertFalse(record["counted_in_scoring"])
        for field in ("inputs", "tokens", "raw", "context"):
            self.assertIsNone(record[field])
        value = check.receipt()
        self.assertEqual(
            value["post_collection_incident_sha256"],
            sha256(incident.read_bytes()).hexdigest(),
        )
        self.assertEqual(value["physical_calls_including_incident"], 81)
        self.assertEqual(value["revalidation"]["cost"]["calls"], 70)
        self.assertEqual(value["original"]["cost"]["calls"], 10)
