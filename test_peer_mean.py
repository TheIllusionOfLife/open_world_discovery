from pathlib import Path
from unittest import TestCase
import json

import calibration_days as c
import use_match as u
import peer_mean as p


def day(h):
    return tuple((1 if j == h else 0) * c.SCALE for j in c.HOURS)


def witness():
    donors = {}
    clients = {}
    for label, main, other in (("u", 9, 19), ("v", 19, 9)):
        for j in range(3):
            donors[f"{label}{j}"] = (label, [day(main if j < 2 else other)] * 2)
            clients[f"{label}_{j}"] = (label, [day(11)] * 4 + [day(main)] * 10)
    return donors, clients


class Collective(TestCase):
    def test_prior_constant_mass(self):
        d = c.total([day(19)] * 2)
        history = [day(9)] * 2
        self.assertEqual(p.pool(c.total(history), [d] * 31), 9)
        self.assertEqual(p.pool(c.total(history), []), 9)
        self.assertEqual(p.pool([0] * 11, [d]), 19)
        self.assertEqual(p.pool([0] * 11, [d, c.total(history)]), 9)

    def test_pairing_and_cost(self):
        names = [f"S_{i}" for i in range(10)]
        self.assertEqual(list(u.assign(names)), list(u.assign(names, seed=460)))
        self.assertNotEqual(list(u.assign(names)), list(u.assign(names, seed=461)))
        self.assertEqual(p.dates(False)[-1], "2017-06-22")
        for perm in p.shuffles("Example", 6):
            self.assertEqual(sorted(perm), list(range(6)))
        sites = {str(i): witness() for i in range(6)}
        r = p.experiment(sites)
        self.assertEqual(r["decision"], dict(collective=True, practical=True))
        self.assertEqual(r["means"]["pool"], 0)
        self.assertAlmostEqual(r["means"]["single"], 1 / 3)
        self.assertEqual(r["means"]["coverage"], 0.5)
        self.assertEqual(r["usage"]["field_reads"], 36 * 48)
        self.assertEqual(r["usage"]["support_sites"], 6)

    def test_information_boundaries(self):
        a, b = witness()
        row = p.plan("Test", a, {i: (v[0], v[1][:4]) for i, v in b.items()})
        self.assertEqual(len(row["u_0"]["shuffle"]), 64)
        self.assertEqual(row["u_0"]["single"], [9, 9, 19])
        b["v_2"] = ("", [day(11)] * 4)
        with self.assertRaises(ValueError):
            p.plan("Test", a, b)
        r = p.plan("Test", a, {i: (v[0], v[1][:4]) for i, v in b.items()})["v_2"]
        self.assertEqual(r["single"], [])
        self.assertEqual(r["coverage"], 15)
        self.assertEqual(r["pool"], 15)
        self.assertEqual(set(r["shuffle"]), {15})
        self.assertEqual(r["all"], 9)

    def test_no_effect_possible(self):
        a, b = witness()
        same = {k: (v[0], [day(9)] * 2) for k, v in a.items()}
        result = p.experiment({str(i): (same, b) for i in range(6)})
        self.assertEqual(result["usage"]["support_sites"], 0)
        self.assertIsNone(result["decision"])

    def test_development(self):
        result = p.study(True)
        self.assertEqual(result["usage"]["learners"], 111)
        self.assertEqual(result["usage"]["able"], 83)
        for a, y in dict(
            pool=0.032632,
            single=0.033387,
            shuffle=0.036597,
            coverage=0.034866,
            fullhigh=0.032621,
        ).items():
            self.assertAlmostEqual(result["means"][a], y, places=6)

    def test_replay(self):
        text = p.render()
        self.assertEqual(
            text.strip(), Path("evidence/peer_mean.json").read_text().strip()
        )
        self.assertEqual(json.loads(text)["usage"], p.screen(False))
