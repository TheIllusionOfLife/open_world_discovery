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


def read_visible(prompt, menu):
    """Execute the two-law rule from the public text alone. Break ties toward M."""
    import re

    lines = prompt.splitlines()
    target = (
        next(line for line in lines if line.startswith("Predict the "))
        .split()[-1]
        .removesuffix(".")
    )
    start = lines.index("input | M | N") + 1
    table = {
        key: (left, right)
        for key, left, right in (line.split(" | ") for line in lines[start : start + 5])
    }
    possible = {0, 1}
    for key, value in re.findall(
        r"^(?:Free|Paid) reading at (\w+): (\w+)\.", prompt, re.M
    ):
        possible = {j for j in possible if table[key][j] == value}
    forecast = table[target][min(possible)]
    if len(menu) == 2:
        return forecast
    options = dict(re.findall(r"^([A-D]): (.*)$", prompt, re.M))
    if len(possible) == 1:
        return next(k for k, v in options.items() if v == f"predict {forecast} now")
    return next(
        k
        for k, v in options.items()
        if v.startswith("test ") and len(set(table[v.split()[1]])) == 2
    )
