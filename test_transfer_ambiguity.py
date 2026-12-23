import unittest
import transfer_ambiguity as t


class Study(unittest.TestCase):
    def test_lossless(self):
        for i in range(30):
            r = t.study("vote", i)
            self.assertEqual(r["mask"], r["raw"])
            if not r["ambiguous"]:
                self.assertEqual(r["single"], r["mask"])
