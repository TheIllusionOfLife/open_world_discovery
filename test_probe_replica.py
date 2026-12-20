import unittest
import probe_replica as study


class TestStudy(unittest.TestCase):
    def test_split(self):
        train, test = study.sets(0)
        self.assertEqual((len(set(train)), len(set(test))), (20, 250))
        self.assertFalse(set(train) & set(test))

    def test_brier(self):
        from probe_design import risk

        t, y = study.board("majority")
        p = [1, 3, 5, 21]
        ids = tuple(range(8))
        self.assertAlmostEqual(
            study.score("majority", p, [ids]), risk(y, [t[j] for j in p], ids), 5
        )

    def test_unanimous(self):
        t, _ = study.board("unanimous")
        self.assertEqual(sum(t[0]), 20)

    def test_parse(self):
        self.assertEqual(study.decode("00001 10111 no 11111 01010"), [1, 23, None, 31])
