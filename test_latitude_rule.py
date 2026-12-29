import unittest
import latitude_rule as m


class Study(unittest.TestCase):
    def test_rule(self):
        self.assertEqual(m.geo(44.8497), 70)
        self.assertEqual(m.geo(47.6806), 200)
        self.assertEqual(m.geo(46.26515), 200)
        self.assertEqual(m.geo(46.2651), 70)
        self.assertEqual([m.geo(a) for a in m.LAT], [70] * 4 + [200] * 4)

    def test_control(self):
        self.assertEqual(m.rank([0] * 8), 70)
        self.assertEqual(m.rank([-1] * 4 + [1] * 4), 1)
        self.assertEqual(m.rank([1] * 4 + [-1] * 4), 70)

    def test_budget(self):
        b = m.c.fit(m.c.load()[0])
        r = m.c.load()[1]
        z = m.compare(b, r, 70, 200)
        self.assertEqual(
            z["paired"], [z["paired"][0], z["paired"][1], 695 - sum(z["paired"][:2])]
        )
        self.assertEqual(
            z["paired"][0] - z["paired"][1], z["hits"][70] - z["hits"][200]
        )
        self.assertEqual(m.compare(b, r, 200, 200)["paired"], [0, 0, 695])

    def test_dev(self):
        for r in m.json.loads((m.ROOT / "site_pair.json").read_text())["sites"]:
            lat = {
                72206: 30.4839,
                72249: 32.835,
                72317: 36.0981,
                72456: 39.0722,
                72649: 44.8497,
                72786: 47.6806,
                70398: 55.0389,
                70273: 61.1567,
            }[r["site"]]
            self.assertEqual(r["choice"], m.geo(lat))

    def test_replay(self):
        self.assertEqual(
            m.render(), (m.ROOT / "latitude_rule.json").read_text().strip()
        )
