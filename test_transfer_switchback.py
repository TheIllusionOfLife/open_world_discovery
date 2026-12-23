import unittest
import transfer_switchback as t


class Study(unittest.TestCase):
    def test_exchange(self):
        for i in range(12):
            a = t.grid(i, 0)
            b = t.grid(i, 1)
            self.assertEqual(a[0][1], b[1][1])
            self.assertEqual(a[0][0], a[1][0])
            self.assertNotEqual(b[1][0], b[1][1])
            self.assertEqual(b[0][0], b[0][1])

    def test_missing(self):
        self.assertEqual(t.missing()["blank"], 76)
        self.assertEqual(t.missing()["notes"], 3)

    def test_swap(self):
        for i in range(12):
            b = t.make(i)
            self.assertNotEqual(b.outputs(b.probes[0])[1], b.outputs(b.probes[1])[1])

    def test_closed(self):
        self.assertEqual(t.codes(1), ["0", "1"])
        self.assertEqual(len(set(t.codes(4))), 16)
        self.assertEqual(t.codes(0), None)
