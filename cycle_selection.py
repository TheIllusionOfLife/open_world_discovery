import json
from frontier_laws import lab, FAMILIES
from cycle_baselines import summary


def table(f, key, gap):
    return lab(f, key, min_gap=gap)


def run():
    return {
        f: {
            name: summary(table(f, f"filter80/{i}", gap) for i in range(200))
            for name, gap in [("first", 0), ("screen", 0.12)]
        }
        for f in FAMILIES
    }


if __name__ == "__main__":
    print(json.dumps(run(), indent=2, ensure_ascii=False))
