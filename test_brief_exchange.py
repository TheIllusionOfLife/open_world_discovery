from random import Random
import unittest

import brief_exchange as e


class Design(unittest.TestCase):
    def test_recover_same_bit_without_giving_probe_id(self):
        tasks = e.tables()
        self.assertEqual(len({t.rows for t in tasks}), 8)
        for t in tasks + [e.make(Random(934), 0, 1)]:
            for bit in (0, 1):
                rows = [row for row in t.rows if row[:2] == (t.first, bit)]
                self.assertEqual(len(rows), 2)
                self.assertEqual(
                    [c for j, c in enumerate("XY", 2) if rows[0][j] != rows[1][j]],
                    [t.useful(bit)],
                )
                for name, row in zip("ABCDEF", t.rows):
                    # Every admissible example independently implies the same hidden bit.
                    msg = e.example(name, row[1] == bit)
                    self.assertFalse(" X" in msg or " Y" in msg)
                    self.assertEqual(row[1] if "matches" in msg else 1 - row[1], bit)
                self.assertEqual(
                    e.prompt(t, "peer", bit).replace("Your colleague", "You"),
                    e.prompt(t, "private", bit),
                )
                self.assertIn(
                    e.example(t.picks[bit], True), e.prompt(t, "survivor", bit)
                )
                self.assertIn(
                    e.example(t.picks[bit], False), e.prompt(t, "refuted", 1 - bit)
                )
        for r in [0, 1]:
            self.assertEqual(sum(x.useful(r) == "X" for x in tasks), 4)
            self.assertEqual(sum(x.useful(r) == x.order[0] for x in tasks), 4)

    def test_shared_response_and_gates(self):
        def run(misses=(), blank=False):
            seen = set()

            def fake(key, txt, menu):
                self.assertNotIn(key, seen)
                seen.add(key)
                _, a, i, r = key.split("/")
                if a == "duplicate":
                    return "X"
                if blank and a == "refuted":
                    return ""
                flip = a == "refuted" and (int(i), int(r)) in misses
                return e.tables()[int(i)].useful(int(r) ^ flip)

            result = e.study(fake)
            self.assertEqual(len(seen), 72)
            self.assertEqual(result["arms"]["duplicate"]["score"], 8)
            return result

        self.assertEqual(run()["outcome"], "positive")
        self.assertEqual(run([(0, 1)])["outcome"], "positive")
        self.assertEqual(run([(0, 1), (1, 1)])["outcome"], "negative")
        self.assertEqual(run(blank=True)["outcome"], "inconclusive")

    def test_switch_after_inference(self):
        self.assertEqual(e.context([8192, 8192], None), 8192)
        self.assertEqual(e.context([], 8192), 8192)
        self.assertIsNone(e.context([], None))
        self.assertIsNone(e.context([4096], 8192))


class Replay(unittest.TestCase):
    def test_evidence(self):
        self.assertEqual(
            e.render().strip(), e.LOG.with_suffix(".json").read_text().strip()
        )
        self.assertEqual(len(e.LOG.read_text().splitlines()), 72)
