import unittest
import probe_fault as study


class TestStudy(unittest.TestCase):
    def test_inversion(self):
        from probe_invent import world

        for g in ("AND", "OR", "XOR"):
            r = study.evaluate(world(g, 0, "fault"), [0])
            self.assertEqual(r["flip"], 1)
            self.assertEqual(r["missing"], 0)
            self.assertEqual(r["known_false"], 0)

    def test_empty(self):
        from probe_invent import world

        self.assertEqual(study.evaluate(world("AND", 1), [])["flip"], 0)
