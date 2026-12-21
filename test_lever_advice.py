import unittest
import lever_advice as d


class TestStudy(unittest.TestCase):
    def test_replay(self):
        a, b = d.choose()[1][0]
        for role in d.NOTES:
            self.assertEqual(d.prompt(a, role), d.prompt(b, role))

    def test_strict(self):
        t = d.RULES["E5+"]
        self.assertEqual(d.measure("E5+", t)["unseen"], 0)
        self.assertEqual(d.measure("E5+", None)["unseen"], 1)

    def test_all(self):
        self.assertEqual(len(d.assignments()), 18)
        self.assertEqual(len(set(d.assignments())), 18)
