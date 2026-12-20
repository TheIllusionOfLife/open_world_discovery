import unittest
import muse_coach as d


class TestStudy(unittest.TestCase):
    def test_code(self):
        for i in range(3):
            self.assertEqual(set(d.menu(i)), set(d.POLICIES))
            self.assertEqual(d.answer("note\n**I**", i), d.menu(i)[-1])
            for t in ["AAA", "A!", "A or B", ""]:
                self.assertIsNone(d.answer(t, i))

    def test_feedback(self):
        src = d.read("draft")
        rows = src["records"]
        n = [d.notes(r, src) for r in rows]
        self.assertEqual(n[0]["fixed"], n[1]["fixed"])
        self.assertNotEqual(n[0]["personal"], n[1]["personal"])
        self.assertEqual(n[0]["solo"], "")
