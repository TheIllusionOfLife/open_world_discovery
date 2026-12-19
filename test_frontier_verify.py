import unittest
import frontier_verify as m


class Tests(unittest.TestCase):
    def test_whitelist(self):
        self.assertEqual(
            m.extract("sum(max(x,y)/(x+y) for x,y in groups) # ..."), "max(x,y)/(x+y)"
        )
        self.assertEqual(m.extract("sum(run() for x,y in groups)"), "0")
        self.assertEqual(m.extract("unrelated text"), "0")

    def test_archive(self):
        labs = [m.lab("circuit", f"unit/{i}") for i in range(30)]
        self.assertEqual(m.verify("min(x,y)", labs)["accepted"], False)
        self.assertTrue(m.verify("max(x,y)", labs)["accepted"])

    def test_weighted(self):
        r = m.lab("cell", "unit")
        self.assertEqual(len(m.skew(r)), 10)
        self.assertEqual(
            m.eval_one("max(x,y)", r, True, True), max(m.values(m.skew(r)))
        )
