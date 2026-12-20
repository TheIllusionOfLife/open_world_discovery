import unittest
import probe_memory as study


class TestStudy(unittest.TestCase):
    def test_patch(self):
        from probe_compile import KEY

        base = {r: "0" for r in KEY}
        new = study.patch(base, ["001", "100"])
        self.assertEqual(base["001"], "0")
        self.assertEqual(new["001"], "1")
        self.assertEqual(study.changes(base, new, ["001", "100"]), (0, 0))

    def test_selector(self):
        self.assertEqual(study.select("AB", list("12345678")), ["1", "2"])
        self.assertIsNone(study.select("AA", list("12345678")))

    def test_reformat(self):
        from probe_compile import KEY

        p = study.reformat(KEY, ["000", "001"], list(KEY))
        self.assertIn("000->0 001->1", p)
        self.assertIn("Rows in order:", p)

    def test_prompt_forwarded(self):
        from unittest.mock import Mock
        from probe_compile import KEY

        s = Mock()
        s.query.return_value = "00000000"
        study.episode(s, 0, KEY)
        self.assertIn("Verified corrections", s.query.call_args.args[2])
