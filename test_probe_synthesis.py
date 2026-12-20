import unittest
import probe_synthesis as study


class TestStudy(unittest.TestCase):
    def test_transfer_excludes_other_domain(self):
        rows = [
            dict(k=k, design=dict(options=[[1, 0, 0], [0, 1, 0], [0, 0, 1]]), errors=v)
            for k, v in [("cpu", [80, 90, 105]), ("bike", [120] * 3)]
        ]
        self.assertEqual(study.history(rows, "cpu"), [80, 90, 105])
        a = study.notes([80, 90, 105])
        self.assertIn("80.00 90.00 105.00", a["true"])
        self.assertIn("90.00 105.00 80.00", a["rotate"])

    def test_effect_of_refusal(self):
        rs = [
            dict(picks={"true": j}, take=[False, True, False], errors=[92, 105, 109])
            for j in range(3)
        ]
        a = study.summarize(rs, "true")
        self.assertEqual(a["missed"], 1)
        self.assertEqual(a["avoided"], 1)
        self.assertEqual(a["harm"], 2)
        self.assertEqual(a["gated"], 101.666667)
        self.assertEqual(study.summarize(rs, "uniform")["raw"], 102)

    def test_deleting_groups_changes_denominator(self):
        self.assertEqual(
            study.ratios(["a", "b", "b"], [[1, 2, 2], [1, 3, 3], [2, 1, 1], [0, 0, 0]]),
            {"full": [140, 80, 0], "a": [150, 50, 0], "b": [100, 200, 0]},
        )

    def test_gate(self):
        vs = dict(true=88, solo=90, user=89, rotate=92, prior=95, uniform=91)
        self.assertTrue(study.passes(vs, [vs]))
        self.assertFalse(study.passes(vs, [vs | {"user": 88}]))
        self.assertFalse(study.passes(vs | {"uniform": 88.1}, [vs]))

    def test_audit_rejects_incorrect_totals(self):
        tag, digest = study.MODELS["26b"]
        row = dict(
            key="a",
            body=dict(model=tag),
            digest=digest,
            runtime=study.PROFILE[2],
            tokens=[1, 3],
        )
        with self.assertRaises(ValueError):
            study.audit([row], dict(calls=1, tokens=[1, 4]))
        with self.assertRaises(ValueError):
            study.audit([row, row], dict(calls=2, tokens=[2, 6]))
