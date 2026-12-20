import unittest
import lens_audit as study


class TestStudy(unittest.TestCase):
    def test_block(self):
        d = study.sensitivity([1, 2, 3, 4] * 3)
        self.assertEqual(d["drop_family"], [2, 3])
        self.assertEqual(d["drop_task"], [2.363636, 2.636364])

    def test_cost(self):
        with self.assertRaises(ValueError):
            study.check_cost([{"tokens": [3, 5]}], {"calls": 1, "tokens": [5, 3]})

    def test_select(self):
        self.assertEqual(study.pick(0, ["bad", "0", "1"]), "0")

    def test_paired(self):
        self.assertEqual(study.field_range(24, "tester", "tester"), [0, 0])
