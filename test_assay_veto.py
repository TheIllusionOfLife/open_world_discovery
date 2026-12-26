import unittest
import assay_veto as v


class VetoTest(unittest.TestCase):
    def test_matched_control(self):
        x = v.actions(2, 3, 4)
        self.assertEqual(len(x), 6)
        for i in range(24):
            if i % 2 == i // 2 % 2:
                self.assertEqual(x["favorite"][i], 2)
                self.assertNotEqual(x["veto"][i], 3)
            else:
                self.assertEqual(len({a[i] for a in x.values()}), 1)

    def test_no_target_in_training(self):
        for c in v.SEGMENTS:
            peer, train, held = v.data(c)
            self.assertEqual([len(p) for p in (peer, train, held)], [58, 120, 180])
            self.assertNotIn(17, peer[0])
            self.assertNotIn(17, train[0])
            self.assertNotIn(18, held[0])

    def test_no_persistent_ban(self):
        row = {7: 0, 8: 0, 12: 0, 16: 1, 18: 1, 19: 1}
        self.assertEqual(v.fit([row] * 12, v.actions(1, 3, 0)["solo"]), 3)
