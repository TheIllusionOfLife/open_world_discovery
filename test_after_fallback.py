import unittest
import after_fallback as study


class TestStudy(unittest.TestCase):
    def test_policy(self):
        v = {"random": 0.6, "fixed": 0.8}
        self.assertEqual(study.fill(dict(valid=True, true=0.4), v)["fixed"], 0.4)
        self.assertEqual(study.fill(dict(valid=False, true=0.5), v)["random"], 0.6)

    def test_bounds(self):
        self.assertTrue(
            all(x["fixed"] >= x["random"] for x in study.baselines().values())
        )
