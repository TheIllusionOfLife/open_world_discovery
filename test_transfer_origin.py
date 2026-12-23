import unittest
import transfer_origin as t


class Study(unittest.TestCase):
    def test_source(self):
        self.assertEqual(
            t.archive("x", 1, 1).replace("You ran", "A peer ran"), t.archive("x", 1, 0)
        )
