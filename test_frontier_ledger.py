import unittest
import tempfile
from pathlib import Path
import sqlite3
import frontier_ledger as m


class Tests(unittest.TestCase):
    def test_costs(self):
        rows = list(m.calls("questions"))
        self.assertEqual(len(rows), 24)
        self.assertEqual(sum(x["input_tokens"] for x in rows), 6294)
        self.assertTrue(all(m.FIELDS <= x.keys() for x in rows))

    def test_export(self):
        r = list(m.calls("learn"))[:2]
        with tempfile.TemporaryDirectory() as t:
            path = Path(t) / "run"
            m.export(path, r)
            with sqlite3.connect(path / "events.sqlite") as db:
                self.assertEqual(
                    db.execute(
                        "select count(*) from events where kind='inference'"
                    ).fetchone(),
                    (2,),
                )
            with self.assertRaises(FileExistsError):
                m.export(path, r)

    def test_deployment(self):
        rows = list(m.deployments())
        self.assertEqual(len(rows), 660)
        self.assertEqual(
            sum(r["score"] == 1 for r in rows if r["condition"] == "live2"), 21
        )
        self.assertTrue(all(x["parent"] for x in rows if x["condition"] == "live2"))
