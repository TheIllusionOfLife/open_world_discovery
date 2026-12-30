import unittest
from collections import Counter

import voluntary_lab as lab


class Layout(unittest.TestCase):
    def test_historical_label_does_not_identify_first_or_second_test(self):
        for family in ("practice", *lab.FAMILIES):
            boards = [lab.board(family, i) for i in range(12)]
            cells = Counter(
                (b.old, b.codes["diagnostic"] < b.codes["redundant"]) for b in boards
            )
            self.assertEqual(
                cells, {(j, early): 3 for j in range(2) for early in (True, False)}
            )

    def test_diagnostic_table_row_balanced(self):
        for family in ("practice", *lab.FAMILIES):
            cells = Counter()
            for i in range(12):
                b = lab.board(family, i)
                table = [
                    line.split()[0] for line in lab.context(b, 0, "").splitlines()[5:10]
                ]
                cells[b.old, table.index(b.rows[3][0]) < table.index(b.rows[2][0])] += 1
            self.assertEqual(
                cells, {(j, early): 3 for j in range(2) for early in (True, False)}
            )
