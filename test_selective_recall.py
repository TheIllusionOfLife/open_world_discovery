import unittest
import selective_recall as m


class Study(unittest.TestCase):
    def test_dev(self):
        grid = m.design()
        self.assertEqual(len(grid), 12)
        self.assertEqual(len(set(m.questions(grid).values())), 180)
        self.assertEqual(m.infer([(13, 8), (91, 1)]), "lowest")
        self.assertEqual(m.infer([(91, 1), (13, 8)]), "lowest")
        self.assertIsNone(m.infer([]))

    def test_rule(self):
        self.assertEqual(m.route("highest", None)["gate"], "command_highest")
        self.assertEqual(m.route("highest", "lowest")["gate"], "none")
        self.assertEqual(m.route("lowest", "lowest")["gate"], "command_lowest")
        self.assertEqual(m.route("lowest", "lowest")["presence"], "none")

    def test_control(self):
        s = m.run(m.script)["summary"]
        self.assertTrue(s["passed"])
        self.assertFalse(s["specific"])
        self.assertEqual(s["calls"], 180)
        self.assertAlmostEqual(s["accuracy"]["gate"], 190 / 300)
        self.assertAlmostEqual(s["break_even"], 0.5)
        self.assertEqual(s["disclosures"]["gate"], 48)
        self.assertAlmostEqual(
            s["accuracy"]["uniform"],
            (s["accuracy"]["always"] * 2 + s["accuracy"]["never"]) / 3,
        )

    def test_hidden(self):
        self.assertEqual(m.break_even(-20, -30), None)
        self.assertEqual(m.break_even(20, 30), 1)
        self.assertAlmostEqual(m.break_even(630, -810), 0.4375)
        self.assertTrue(m.accept(216, 324, -108, [30, 30], [30, 30]))
        self.assertFalse(m.accept(215, 324, -108, [30, 30], [30, 30]))
        self.assertFalse(m.accept(300, 400, -110, [30, 30], [30, 30]))

    def test_budget(self):
        s = m.run(lambda *args: "")["summary"]
        self.assertIsNone(s["passed"])
        self.assertEqual(s["missing"], 180)
        self.assertEqual(s["accuracy"]["gate"], 0.4)

    def test_replay(self):
        self.assertEqual(
            m.render(), (m.ROOT / "selective_recall.json").read_text().strip()
        )

    def test_ineligible_notes_do_not_trigger_inference(self):
        from unittest.mock import Mock, patch

        data = m.histories()
        ask = Mock()
        bad = [(data[0][0], "lowest")] + data[1:]
        empty = [(data[0][0], "")] + data[1:]
        for history in (bad, empty, data[:-1], []):
            with patch.object(m, "histories", return_value=history):
                s = m.run(ask)["summary"]
                self.assertIsNone(s["passed"])
                self.assertEqual(s["calls"], 0)
                ask.assert_not_called()

    def test_archive_errors_remain_errors(self):
        from unittest.mock import patch

        with patch.object(
            m, "histories", side_effect=ValueError("prior replay changed")
        ):
            with self.assertRaisesRegex(ValueError, "prior replay changed"):
                m.run(m.script)
