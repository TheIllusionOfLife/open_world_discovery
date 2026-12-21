import unittest
import encore_transfer as d


class TestStudy(unittest.TestCase):
    def test_prompts(self):
        import json
        from lever_branch import ROOT

        old = [
            json.loads(x)["body"]["messages"][0]["content"]
            for x in (ROOT / "lever_final.jsonl").read_text().splitlines()
        ]
        for model in ("muse", "gemma"):
            req = d.requests(model)
            self.assertEqual([p for m, _, p in req if m == model], old)
            self.assertEqual(len(set(k for _, k, _ in req)), 24)

    def test_development_only(self):
        from lever_decision import read

        self.assertEqual(
            d.calibrate(d.read("accounts")["sensitivity"]["gemma"]["records"])[
                "selected"
            ],
            read("decision")["selected"],
        )
        self.assertEqual(
            d.calibrate([dict(E=[None, None], Q=[None, None])] * 6)["selected"], 0.5
        )
        self.assertGreater(
            d.calibrate([dict(E=["E", "E"], Q=["Q", "Q"])] * 6)["selected"], 0.8
        )

    def test_signals(self):
        class Fixed:
            def ask(s, model, key, prompt, budget, limit, *, think):
                self.assertEqual((budget, limit, think), (1024, 300, "low"))
                return dict(seconds=1, limit=limit, reason="stop", response="M")

        out = d.collect(Fixed(), "muse")
        self.assertEqual((out["stable"], out["total"]), (0, 12))
        self.assertEqual(out["states"], {"ok": 24})
