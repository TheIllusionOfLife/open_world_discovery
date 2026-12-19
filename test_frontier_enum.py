import unittest
import frontier_enum as m


class Tests(unittest.TestCase):
    def test_preserve(self):
        from unittest.mock import Mock

        s = Mock()
        s.query.return_value = "B"
        self.assertEqual(m.Required(s).query("26b", "same", "unchanged"), "B")
        s.query.assert_called_once_with("26b", "same", "unchanged", "json", 24, 0)
        s.query.return_value = None
        with self.assertRaises(ValueError):
            m.Required(s).query("26b", "same", "unchanged")

    def test_cost(self):
        self.assertEqual(
            m.stats([["A", "B", "A"], ["C", "C", "B"]]), dict(distinct=2, switches=3)
        )
