import unittest
import frontier_scope as m


class Tests(unittest.TestCase):
    def test_cases(self):
        for i in range(6):
            x = m.case(i)
            self.assertNotEqual(x["stable"], x["moving"])
            self.assertEqual(x["stable"], x["order"][x["index"]])

    def test_storage(self):
        self.assertEqual(m.memory("store", "B", 1), m.memory("store", "A", 1))
        self.assertNotEqual(m.memory("check", "B", 1), m.memory("check", "A", 1))
        self.assertNotIn("position", m.memory("fact", "A", 2))
