import unittest
import assay_ambiguity as a


class Ties(unittest.TestCase):
    def test_rotate_no_overlap(self):
        roles = [a.roles(i) for i in range(4)]
        self.assertTrue(all(len(act) == 18 for fold in roles for act in fold))
        self.assertEqual(len({id(row) for fold in roles for row in fold[0]}), 72)

    def test_message_width_and_pairing(self):
        for j in range(20):
            x = a.messages([0, 2, 3], j)
            self.assertEqual(len(set(x["repeat"])), 1)
            self.assertEqual(len(set(x["set"])), 2)
            self.assertEqual(x["repeat"][0], x["replace"][0])
            self.assertEqual(x["repeat"][0], x["set"][0])
            self.assertTrue(all(len(p) == 2 for p in x.values()))
            self.assertTrue(
                all(tuple(p) == (1, 1) for p in a.messages([1], j).values())
            )

    def test_all_equal_spectra(self):
        flat = [(True,) * 11] * 18
        self.assertEqual(a.tied(flat, 5), [0, 1, 2, 3])

    def test_held_goal_does_not_affect_lesson(self):
        held, ref, peer, train = a.roles(0)
        b = a.bits(ref, peer)
        x = a.bits(ref, train)

        def flip(rows):
            return [r[:2] + (not r[2],) + r[3:] for r in rows]

        self.assertEqual(
            a.practice(b, x[:4], 2, 0), a.practice(flip(b), flip(x[:4]), 2, 0)
        )
