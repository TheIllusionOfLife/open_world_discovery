import json
import unittest
import load_contrast as c


class Contrast(unittest.TestCase):
    def test_rule(self):
        self.assertEqual(c.choose([0] * 24), (0, 2))
        self.assertFalse(c.decision([0, 1], [0, 2], (0, 1)))
        self.assertFalse(c.decision([0, -1], [0, 2], (0, 1)))
        self.assertTrue(c.decision([0, 1.001], [0, 2], (0, 1)))
        self.assertEqual(len(c.PAIRS), 66)

    def test_dev(self):
        data = c.load()
        rows = list(c.collect(data, True))
        for wd, n in [(2, 119), (6, 106)]:
            self.assertEqual(c.choose(c.shape(data, wd)), (4, 18))
            self.assertEqual(
                c.shape(data, wd),
                c.shape({k: r for k, r in data.items() if k[0] % 10 <= 1}, wd),
            )
            self.assertEqual(sum(r["adopt"] for r in rows if r["wd"] == wd), n)

    def test_hidden(self):
        x = [1.0] * 24
        u = [0.0] * 24
        u[2] = 3.0
        x[2] = 4.0
        a = c.evaluate(x, u)
        self.assertTrue(a["adopt"])
        x[1] = 99.0
        self.assertEqual(c.evaluate(x, u)["adopt"], a["adopt"])
        x[1] = 1.0
        x[6] = 100.0
        b = c.evaluate(x, u)
        self.assertNotEqual(a.pop("random"), b.pop("random"))
        self.assertEqual(a, b)

    def test_control(self):
        r = [
            dict(flat=2, peer=1, adopt=True),
            dict(flat=6, peer=9, adopt=False),
            dict(flat=4, peer=7, adopt=True),
        ]
        g = c.retention(r)
        self.assertEqual(g["benefit"], 1)
        self.assertEqual(g["prevented"], 0.5)
        self.assertEqual(c.retention(r[1:])["benefit"], 0)

    def test_replay(self):
        z = c.run()
        self.assertEqual(len(z["rows"]), 148 * 8)
        self.assertEqual(z, json.loads((c.ROOT / "load_contrast.json").read_text()))
