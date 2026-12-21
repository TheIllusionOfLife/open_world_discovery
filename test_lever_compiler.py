import unittest
import lever_compiler as d


class TestStudy(unittest.TestCase):
    def test_compiler(self):
        for a, b in d.PAIRS:
            self.assertEqual(d.compile_rule(a, "Q"), d.RULES[b])
            self.assertEqual(d.compile_rule(b, "E"), d.RULES[a])

    def test_key(self):
        for k in d.KEYS:
            for flip in (0, 1):
                p, options = d.family(k, flip)
                self.assertEqual(set(options.values()), {"E", "Q"})
                self.assertIn(d.NOTES[k[0]], p)

    def test_menu(self):
        for k in d.KEYS:
            p, m = d.wires(k)
            self.assertIn(k, m.values())
            self.assertEqual(len(m), 6 if k[0] == "E" else 8)

    def test_reject(self):
        self.assertIsNone(d.decode("A.", {"A": "E"}))
