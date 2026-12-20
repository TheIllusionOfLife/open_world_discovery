import unittest
import lens_miss as study


class TestStudy(unittest.TestCase):
    def test_order(self):
        self.assertEqual(study.worst([-5, 3, 8, -3, 1]), [2, 0, 1, 3])

    def test_no_target(self):
        from lens_reset import base

        msg = study.note(base()[0])
        self.assertEqual(len(msg.splitlines()), 5)
        self.assertNotIn(base()[0]["best"], msg)
