import unittest
from pathlib import Path

import balloon_reply as r


class Protocol(unittest.TestCase):
    def test_six_cell_witness(self):
        train = [
            ((a, 0, b, 0), (int(b > a), int(b <= a)))
            for a in range(2)
            for b in range(3)
        ]
        fit = r.fit(train)
        self.assertAlmostEqual(fit["live"]["error"], 0)
        self.assertAlmostEqual(fit["parallel"]["error"], 1 / 6)
        self.assertEqual(
            [r.select(fit["live"], x) for x, y in train], [int(y[0]) for x, y in train]
        )
        self.assertEqual(fit["parallel"]["upper"][0], fit["parallel"]["upper"][1])

    def test_ties_replay_and_calendar(self):
        tied = r.fit([((0, 0, 0, 0), (2, 2))] * 3)
        self.assertEqual(tied["live"]["ties"], 28**3)
        self.assertEqual(tied["parallel"]["ties"], 28**2)
        self.assertEqual(r.select(tied["live"], (4, 4, 4, 4)), 0)
        self.assertEqual(r.replay([1, 0, 0, 1], 0), [0, 1, 0, 0])
        self.assertEqual(
            r.shuffle_loss(["m", "m", "n"], [1, 0, 0], [(1, 5), (7, 5), (3, 50)]),
            [3, 6, 3],
        )

    def test_bounds_are_absolute_and_weight_stations_equally(self):
        # First site has two days with opposite signed errors, second has one.
        def site(xys):
            return dict(
                n=len(xys),
                gaps={
                    a: dict(
                        bound=sum(abs(v) for v in xys) / len(xys),
                        gain=sum(xys) / len(xys),
                    )
                    for a in r.BASIS
                },
            )

        self.assertEqual(r.bounds([site([2, -2]), site([6])]), {a: 4 for a in r.BASIS})

    def test_shared_draws_with_missing_month_keep_station_intervals(self):
        def block(size, value):
            return (size, 0, value * size, 0, *(size * value for _ in r.ARMS))

        one = {m: block(1, 2) for m in range(36)}
        two = {m: block(5, 6) for m in range(35)}
        avg, individual = r.intervals([one, two])
        self.assertEqual(avg["fixed"], [4, 4])
        self.assertEqual(avg["mae"]["live"], [4, 4])
        self.assertEqual(individual[0]["fixed"], [2, 2])
        self.assertEqual(individual[1]["mae"]["live"], [6, 6])
        up = {m: block(1, m) for m in range(36)}
        down = {m: block(1, 35 - m) for m in range(36)}
        avg, individual = r.intervals([up, down])
        self.assertEqual(avg["fixed"], [17.5, 17.5])
        self.assertLess(individual[1]["fixed"][0], 17.5)

    def test_decisions_do_not_use_scores(self):
        train = [
            ((a, 0, b, 0), (int(b > a), int(b <= a)))
            for a in range(2)
            for b in range(3)
        ]
        model = r.fit(train)
        h = {p: i for i, p in enumerate(r.x.P)}
        obs = r.x.anchors(h)
        changed = h | {p: 200 for p in r.x.T + r.x.Q}
        self.assertEqual(obs, r.x.anchors(changed))
        self.assertEqual(
            r.select(model["live"], obs), r.select(model["live"], r.x.anchors(changed))
        )


class Evidence(unittest.TestCase):
    def test_replay(self):
        self.assertEqual(
            r.render(), Path("evidence/balloon_reply.json").read_text().strip()
        )
