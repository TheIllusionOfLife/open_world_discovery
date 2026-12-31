from itertools import product
from pathlib import Path
import unittest

import solar_archive as s


class Memory(unittest.TestCase):
    def test_byte_limit_and_clip(self):
        for k in range(5):
            for v in product(range(4), repeat=k):
                code = s.pack(v)
                self.assertTrue(0 <= code <= 255)
                self.assertEqual(s.unpack(code, k), list(v))
        for v in ([4], [1] * 5, [-1]):
            with self.assertRaises(ValueError):
                s.pack(v)
        a = s.chain([[3, 0, 0, 0], [3, 0, 0, 0]], [[0, 1, 2, 3]] * 2)
        self.assertEqual(a[1]["clipped"], 3)
        self.assertEqual(s.unpack(a[1]["memory"]["recursive"], 4), [0, 3, 3, 3])

    def test_witness_and_order(self):
        v = [[0, 3, 0, 0], [0, 2, 0, 3], [0, 2, 3, 0], [3, 2, 0, 0], [3, 2, 0, 0]]
        seq = s.chain(v, [[3, 2, 1, 0]] * 5)
        self.assertEqual(
            seq[-1]["choice"],
            dict(recursive=1, pooled=1, last=0, reset=0, vote=0, ghi=0),
        )
        self.assertEqual(s.unpack(seq[3]["memory"]["vote"], 4), [1, 3, 2, 0])
        self.assertEqual(seq[4]["memory"], {})
        self.assertEqual(s.chain([[1] * 4], [[2, 1, 0, 3]])[0]["choice"]["reset"], 2)
        self.assertEqual(seq[:3], s.chain(v[:3], [[3, 2, 1, 0]] * 3))

    def test_earlier_ties_and_humidity(self):
        self.assertEqual(s.hits([0, 1, 5, 1, 2], [1, 1, 0, 3, 2]), [0, 1, 1, 1])
        self.assertEqual(s.hits([1, 0, 2, 6, 0], [0, 1, 2, 3, 3]), [0, 1, 0, 1])

    def test_common_calendar(self):
        days, records = s.read()
        self.assertEqual(len(days), 387)
        self.assertEqual(days, sorted(set(days)))
        self.assertEqual(len(days[9:]), 18 * 21)
        for key in "ab":
            self.assertTrue(all(len(records[key][d]) == 2 for d in days))


class Evidence(unittest.TestCase):
    def test_replay(self):
        self.assertEqual(
            s.render(), Path("evidence/solar_archive.json").read_text().strip()
        )
