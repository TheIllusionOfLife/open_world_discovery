from unittest import TestCase
from unittest.mock import patch
import json
import pressure_note as n
import sounding_choice as x


class Notes(TestCase):
    def test_dev(self):
        source, dev, *_ = x.load()
        bank = x.library(source)
        self.assertEqual(n.fit(bank), [43670, -673, 2547, 252, -397])
        r = n.evaluate(
            dev, bank, n.fit(bank), [n.fit(bank, 38117 + i) for i in range(64)]
        )
        self.assertEqual(r["n200"], 431)
        self.assertAlmostEqual(r["loss"]["note"], 2.73475488, 7)
        self.assertAlmostEqual(r["loss"]["broken"], 3.2125, 5)
        self.assertAlmostEqual(r["ceiling"], 0.64336919, 7)

    def test_hidden(self):
        with patch("pressure_note.x.load", side_effect=AssertionError):
            self.assertEqual(
                n.retained([1, 1, 0, 0, 0], [(-10, 2, 0, 0), (-9, 0, 0, 0)]), [0, 1]
            )
        with self.assertRaises(ValueError):
            n.retained([1] * 5, [(0,) * 5])

    def test_control(self):
        rows = [
            (d, (), [float(i), 0])
            for i, d in enumerate(["20200101", "20200110", "20200201", "20200202"])
        ]
        self.assertEqual(n.targets(rows), [0, 1, 2, 3])
        y = n.targets(rows, 1)
        self.assertEqual(sorted(y[:2]), [0, 1])
        self.assertEqual(sorted(y[2:]), [2, 3])
        self.assertNotEqual(y, n.targets(rows))

    def test_rule(self):
        g = dict(slope=0.05, broken=0.10, matched=0.10, fixed=0.10, lookup=-0.05)
        self.assertTrue(n.gate([g, g], [0.05, 0.95])["passed"])
        self.assertFalse(n.gate([g, {**g, "lookup": -0.051}], [0.1, 0.9])["passed"])
        self.assertFalse(n.gate([g, {**g, "slope": 0}], [0.1, 0.9])["passed"])
        self.assertFalse(n.gate([g, g], [0.04, 0.95])["passed"])

    def test_replay(self):
        self.assertEqual(
            json.loads(json.dumps(n.run())),
            json.loads((x.ROOT / "pressure_note.json").read_text()),
        )
