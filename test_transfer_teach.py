import unittest
import transfer_teach as t


class Study(unittest.TestCase):
    def test_mapping(self):
        self.assertEqual(t.parse("AB" * 6, "AB"), [0, 1] * 6)
        self.assertEqual(t.parse("AB" * 6, "BA"), [1, 0] * 6)
        self.assertIsNone(t.parse("AB", "AB"))

    def test_panel(self):
        a = t.panel(1, "train")
        b = t.panel(1, "test")
        self.assertNotEqual(a, b)
        self.assertEqual(sum(y for _, y in a), 6)

    def test_private(self):
        self.assertEqual(t.note("a" * 221), "")
        self.assertNotIn("train", t.exam("", t.panel(1, "test"), "AB"))
