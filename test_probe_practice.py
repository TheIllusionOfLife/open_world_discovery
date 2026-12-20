import unittest
import probe_practice as study


class TestStudy(unittest.TestCase):
    def test_split(self):
        a, b = study.partition("AND")
        self.assertEqual((len(a), len(b)), (12, 198))
        self.assertFalse(set(a) & set(b))

    def test_same(self):
        from probe_invent import world, evaluate, PAIRS

        w = world("XOR", 3)
        ids = tuple(["".join(p) for p in PAIRS].index(x) for x in w["pairs"])
        self.assertAlmostEqual(
            study.loss("XOR", (1, 2, 4), (ids,)), evaluate(w, [1, 2, 4])[0], 5
        )

    def test_collision(self):
        self.assertIsNotNone(study.collision("AND", [0, 0, 0]))
