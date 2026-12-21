import unittest
import lever_final as d


class TestStudy(unittest.TestCase):
    def test_partition(self):
        self.assertEqual(len(d.HELD), 55)
        self.assertNotIn((0, 1, 2), d.HELD)
        self.assertEqual(sum(d.partition().values()), 770)

    def test_unchanged(self):
        for k in d.RULES:
            a = d.result("unit", d.HELD[0], k, "E", 0.5)
            b = d.result("unit", d.HELD[0], k, "Q", 0.5)
            self.assertEqual(a, b)

    def test_notes(self):
        for i in range(6):
            for k in "EQ":
                self.assertNotEqual(d.note(i, k), d.story(i, k))

    def test_gate(self):
        self.assertTrue(d.accept([0.01, 0.02, 0.001, 0.003]))
        self.assertFalse(d.accept([0.01, 0.02, 0.001, 0]))

    def test_usage(self):
        self.assertEqual(sum(d.usage().values()), 199)
