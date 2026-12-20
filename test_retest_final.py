import unittest
import retest_final as d


class TestStudy(unittest.TestCase):
    def test_gate(self):
        g = {
            "old": [0.05, 0, 0.18],
            "self": [0.1, 0, 0.15],
            "prior": [0.1, 0, 0.14],
            "decoder": [0.1, 0, 0.12],
            "tester": [0.06, 0, 0.1175],
        }
        z = dict(all=g, first=g, second=g)
        self.assertTrue(all(d.gates(z).values()))
        g["decoder"] = [0.1, 0, 0.1199]
        self.assertFalse(all(d.gates(z).values()))

    def test_clusters(self):
        labels = [d.cluster(i) for i in range(128)]
        self.assertEqual(len(set(labels)), 16)
        for a in set(labels):
            self.assertEqual(labels.count(a), 8)

    def test_usage(self):
        self.assertEqual(d.usage()["calls"], 22)

    def test_pin(self):
        with self.assertRaises(ValueError):
            d.check("select", "bad")

    def test_direct(self):
        self.assertEqual(
            d.direct("2. 11=0 00=1 10=1. Tester: the missing output was 0."), "1010"
        )
        with self.assertRaises(ValueError):
            d.direct("2. 11=0 11=1 10=1. Tester: the missing output was 0.")
        self.assertEqual(d.from_logs(), d.cards())
