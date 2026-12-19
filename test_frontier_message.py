import unittest
import frontier_message as m


class Tests(unittest.TestCase):
    def test_logic(self):
        reps = m.encode("CAB", "A")
        self.assertIn("2", reps["method"])
        self.assertNotIn("A", reps["exclusion"])
        self.assertIn("B", reps["exclusion"])
        self.assertEqual(len(reps), 5)

    def test_components(self):
        self.assertEqual(
            m.assemble(
                [(2, "BCA", "A"), (0, "CAB", "B"), (1, "BAC", "A")],
                lambda order, x: "ABC"[order.index(x)],
            ),
            "CBC",
        )
        self.assertEqual(
            m.assemble([(j, "ABC", "C") for j in range(3)], lambda o, x: None), "AAA"
        )
