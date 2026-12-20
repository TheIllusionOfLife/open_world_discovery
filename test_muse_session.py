import unittest
import muse_session as d


class TestStudy(unittest.TestCase):
    def test_strict(self):
        for t, w in [
            ("A", "ok"),
            (" A ", "ok"),
            ("A.", "format"),
            ("", "empty"),
            ("A B", "format"),
            ("a", "format"),
        ]:
            self.assertEqual(d.status(t, "stop", 1, 45), w)
        self.assertEqual(d.status("A", "length", 1, 45), "length")
        self.assertEqual(d.status("A", "stop", 46, 45), "timeout")

    def test_same(self):
        a, b = [d.request(m, "test", 512) for m in d.MODELS]
        self.assertEqual(a["messages"], b["messages"])
        self.assertEqual(a["options"], b["options"])
        self.assertNotIn("format", a)

    def test_missing(self):
        m = d.panels()["cal"][0]
        t = d.measure(
            m,
            {
                "raw": "A",
                "reason": "length",
                "seconds": 2,
                "limit": 45,
                "tokens": [1, 512],
            },
        )
        self.assertFalse(t["hit"])
        self.assertEqual(t["loss"], 1)
        self.assertIsNone(d.summary([t])["conditional"])

    def test_pass(self):
        self.assertTrue(
            d.passed({"goal": {"loss": 1}, "concrete": {"loss": 0.95, "rate": 0.5}})
        )
        self.assertFalse(
            d.passed({"goal": {"loss": 1}, "concrete": {"loss": 0.96, "rate": 1}})
        )
