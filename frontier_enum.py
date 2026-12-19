"""Repeat the cut experiment with constrained decoding and no silent defaults."""

import frontier_cut
from relay import main


class Required:
    def __init__(self, s):
        self.s = s

    def query(self, model, key, prompt, mode="text", limit=24, seed=0):
        if mode != "text":
            raise ValueError("unexpected input mode")
        result = self.s.query(model, key, prompt, "json", limit, seed)
        if result is None:
            raise ValueError("invalid constrained choice")
        return result


def stats(paths):
    return dict(
        distinct=len(set(map(tuple, paths))),
        switches=sum(a != b for path in paths for a, b in zip(path, path[1:])),
    )


def run(s):
    data = frontier_cut.run(Required(s))
    return dict(
        behavior={
            a: stats([[x["choices"][a] for x in b] for b in data["blocks"]])
            for a in data["blocks"][0][0]["choices"]
        },
        **data,
    )


if __name__ == "__main__":
    main(run)
