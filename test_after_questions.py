import unittest
import after_questions as study


class TestStudy(unittest.TestCase):
    def test_matching(self):
        self.assertEqual(len(set(map(lambda q: len(q.split()), study.QUESTIONS))), 1)
        a = study.assign()
        self.assertEqual(len(a), 12)
        self.assertTrue(
            all(
                x["C"] == int(bool(r["plan"]))
                for x, r in zip(a, study.load("practice"))
            )
        )

    def test_control(self):
        self.assertEqual({x["A"] for x in study.assign()}, {2})
