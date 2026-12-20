import unittest
import muse_menus as d


class TestStudy(unittest.TestCase):
    def test_unique(self):
        panels = d.panels()
        old = {d.signature(c["menu"]) for c in d.cases()}
        new = {d.signature(m) for ms in panels.values() for m in ms}
        self.assertEqual(len(new), 24)
        self.assertFalse(old & new)

    def test_balance(self):
        for ms in d.panels().values():
            self.assertEqual(sorted(d.best(m) for m in ms), list(d.LABELS))
            self.assertEqual(
                sorted(list(m).index(d.best(m)) for m in ms), list(range(8))
            )
            for m in ms:
                self.assertEqual(len(set(zip(*m.values()))), 8)
                self.assertEqual(list(m.values()).count("00000000"), 0)
                self.assertEqual(d.regret(m, None), 1)
                self.assertEqual(d.regret(m, d.best(m)), 0)

    def test_invariant(self):
        m = d.panels()["train"][0]
        q = {
            k: "".join(str(1 - int(b)) for b in c[::-1]) for k, c in reversed(m.items())
        }
        self.assertEqual(d.signature(m), d.signature(q))
