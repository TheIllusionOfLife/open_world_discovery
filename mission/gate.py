"""Offline mission checks and thin dispatch to the installed research-guard."""

import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

M = Path("mission")
G = Path("research/guard")
LOCK = M / "lock.json"
SHA = r"[0-9a-f]{40}"


def require(ok, message):
    if not ok:
        raise ValueError(message)


def fields(row, names):
    for key in names.split():
        require(isinstance(row.get(key), str) and row[key].strip(), "missing " + key)


def read(path):
    return json.loads(Path(path).read_text(encoding="utf8"))


def git(*args, optional=False):
    r = subprocess.run(["git", *map(str, args)], capture_output=True)
    if r.returncode and not optional:
        raise ValueError(r.stderr.decode().strip() or "Git history unavailable")
    return r.stdout if not r.returncode else None


def safe(name):
    p = Path(name)
    require(not p.is_absolute() and ".." not in p.parts and p.parts, "unsafe path")
    require(
        p.resolve().is_relative_to(Path.cwd()) and not p.is_symlink(), "unsafe path"
    )
    return p


def pinned(link, label, full):
    sha, _, name = link.partition(":")
    require(re.fullmatch(SHA, sha) and name, label + " needs commit:path")
    safe(name)
    if full:
        require(
            git("merge-base", "--is-ancestor", sha, "HEAD", optional=True) is not None,
            label + " outside history",
        )
        require(
            git("cat-file", "-t", link, optional=True) == b"blob\n", label + " missing"
        )
    return sha


def trusted(c, path):
    return git("show", f"refs/remotes/origin/{c['default']}:{path}", optional=True)


def constitution(full):
    lock = read(LOCK)
    files = lock["files"]
    require(
        {"charter.json", "history.json", "legacy.txt", "gate.py"} <= files.keys(),
        "missing charter or gate pins",
    )
    for name in files:
        require(Path(name).name == name, "invalid lock filename")
        require(
            hashlib.sha256((M / name).read_bytes()).hexdigest() == files[name],
            "unapproved " + name,
        )
    c = read(M / "charter.json")
    fields(
        c,
        "repo default id owner objective source success non_goals constraints mechanisms",
    )
    profile = read(".research-guard.json")
    require(
        c["id"] == lock["mission"] and c["repo"] == profile["repo"],
        "mission/profile mismatch",
    )
    require(
        c["core"] and not set(c["core"]).intersection(c["support"]), "route overlap"
    )
    if full:
        base = trusted(c, LOCK)
        if base is None:
            # Pre-adoption review only. An agent cannot silently edit the first pin.
            first = git(
                "log", "--diff-filter=A", "--format=%H", "--", LOCK
            ).splitlines()
            require(len(first) == 1, "missing or replaced mission lock")
            base = git("show", first[0].decode() + ":" + str(LOCK))
        require(base == LOCK.read_bytes(), "unapproved lock change")
    history = read(M / "history.json")
    require(history["findings"], "missing history")
    for row in history["findings"]:
        fields(row, "path result drift decision")
        pinned(history["commit"] + ":" + row["path"], "history", full)
    return c, files["charter.json"], history


def permalink(link):
    return re.fullmatch(
        r"https://github.com/[\w.-]+/[\w.-]+/(issues|pull)/\d+"
        r"#(issuecomment-|pullrequestreview-)\d+",
        link,
    )


def approval(c, p, action, full):
    folder = "confirmations" if action == "confirmation" else "approvals"
    path = M / folder / (p["key"] + ".json")
    require(path.is_file(), action + " requires human approval")
    if full:
        require(
            trusted(c, path) == path.read_bytes(), "approval missing on reviewed base"
        )
    a = read(path)
    require(
        a["owner"] == c["owner"]
        and a["action"] == action
        and all(a[k] == p[k] for k in ("mission", "previous", "route", "key")),
        "approval scope mismatch",
    )
    require(
        permalink(a["record"]),
        "approval needs human decision permalink",
    )
    return a


class Ledger:
    def __init__(self, full):
        self.full = full
        self.c, self.sha, self.history = constitution(full)
        self.rows = []
        self.previous = "history"
        self.noise = self.since = 0
        self.pending = None
        self.core = None
        self.downstream = None
        self.decision = None
        self.seen = set()

    def due(self):
        return (
            self.since >= 5
            or self.noise >= 3
            or self.decision in ("pivot", "stop", "review")
        )

    def plan(self, p):
        require(not self.pending, "unfinished protocol")
        fields(
            p,
            "mission charter previous route author role key status source gap confirmation "
            "advance_mission "
            "matched_cost if_positive if_negative if_unknown question rival alternatives "
            "discrimination unit split budget metric stop basis control prediction reject",
        )
        require(p["mission"] == self.c["id"], "wrong mission")
        require(p["charter"] == self.sha, "stale charter")
        require(p["previous"] == self.previous, "stale previous decision")
        require(
            p["status"] == "planned" and p["kind"] == "hypothesis",
            "invalid plan status",
        )
        require(re.fullmatch(r"[A-Za-z0-9][\w.-]*", p["key"]), "invalid key")
        for k in ("key", "question"):
            token = (k, re.sub(r"[\W_]", "", p[k].casefold()))
            require(token not in self.seen, "duplicate " + k)
            self.seen.add(token)
        require(
            len({p[k].strip() for k in ("if_positive", "if_negative", "if_unknown")})
            == 3,
            "indistinguishable decisions",
        )
        for key in ("check", "replay"):
            cmd = p.get(key)
            require(
                isinstance(cmd, list)
                and len(cmd) >= 2
                and all(isinstance(v, str) and v.strip() for v in cmd)
                and cmd[0] in ("uv", "python3", "pytest", "bun", "make"),
                key,
            )
        require(p["check"] != p["replay"], "replay separately")
        pinned(p["source"], "source", self.full)
        role, r = p["role"], p["route"]
        require(
            role in ("core", "support") and r in self.c[role], "invalid role or route"
        )
        if self.downstream:
            require(
                role == "core" and r == self.downstream,
                "run downstream core test first",
            )
        if role == "support":
            fields(p, "downstream unit_cost necessity")
            require(
                p["downstream"] in self.c["core"]
                and type(p.get("cap")) is int
                and p["cap"] > 0,
                "support needs bounded cap and downstream core",
            )
        target = r if role == "core" else p["downstream"]
        changed = self.core and target != self.core
        pause = self.noise >= 3 or self.decision in ("pivot", "stop")
        if self.due() or changed or "strategy" in p:
            s = p.get("strategy")
            require(isinstance(s, dict), "strategic review required: add strategy")
            fields(
                s,
                "reviewer record through next_key action history gap drift ceiling "
                "returns cost alternatives rationale",
            )
            require(
                s["through"] == self.previous and s["next_key"] == p["key"],
                "stale strategy",
            )
            require(
                s["reviewer"].strip().casefold() != p["author"].strip().casefold(),
                "independent reviewer",
            )
            require(s["record"] != p["source"], "separate review record")
            if not permalink(s["record"]):
                pinned(s["record"], "review record", self.full)
            require(s["action"] in ("continue", "pivot", "resume"), "strategy stopped")
            require(not pause or s["action"] != "continue", "route paused")
            require(not changed or s["action"] == "pivot", "pivot required")
            if s["action"] != "continue":
                permission = approval(self.c, p, s["action"], self.full)
                require(permission["record"] != s["record"], "separate human approval")
            self.since = 0
            if s["action"] != "continue":
                self.noise = 0
        self.core = target
        self.downstream = target if role == "support" else None
        self.pending = p

    def result(self, slug, a):
        p = self.pending
        fields(
            a,
            "contract status outcome observation update alternative cost limits credit "
            "evidence decision next counterfactual",
        )
        require(a["outcome"] in ("positive", "negative", "inconclusive"), "outcome")
        require(a["decision"] in ("continue", "pivot", "stop", "review"), "decision")
        require(a["next"] != a["counterfactual"], "counterfactual")
        require(
            a["status"] in ("completed", "exploratory", "independently_confirmed"),
            "status",
        )
        require(
            not any(k in a for k in ("novel", "novelty", "reproduced")),
            "no self-certification",
        )
        if a["status"] == "independently_confirmed":
            receipt = approval(self.c, p, "confirmation", self.full)
            fields(receipt, "reviewer independent_data")
            require(
                receipt["reviewer"] != p["author"]
                and receipt["independent_data"] != p["source"],
                "independent confirmation required",
            )
            pinned(receipt["independent_data"], "confirmation", self.full)
        if a["status"] == "exploratory":
            require(
                a["outcome"] == "inconclusive", "exploratory evidence cannot decide"
            )
        path = G / slug / "protocol.json"
        proof = safe(a["evidence"])
        require(
            proof.is_file()
            and proof.stat().st_size
            and proof not in (path, path.with_name("analysis.json")),
            "missing distinct evidence",
        )
        sha = pinned(a["contract"], "freeze", self.full)
        require(a["contract"] == f"{sha}:{path}", "wrong freeze path")
        if self.full:
            require(
                git("show", a["contract"]) == path.read_bytes()
                and git("cat-file", "-e", f"{sha}^:{path}", optional=True) is None,
                "protocol differs from freeze",
            )
            for link in [
                p["source"],
                *([p["strategy"]["record"]] if "strategy" in p else []),
            ]:
                if not permalink(link):
                    git("merge-base", "--is-ancestor", link.split(":")[0], sha + "^")
            for f in (proof, path.with_name("analysis.json")):
                require(
                    git("show", f"HEAD:{f}", optional=True) == f.read_bytes()
                    and git("show", f"{sha}:{f}", optional=True) != f.read_bytes(),
                    "freeze must precede tracked results",
                )
            if self.rows:
                prior = G / self.previous / "analysis.json"
                require(
                    git("show", f"{sha}:{prior}", optional=True) == prior.read_bytes(),
                    "decision changed since next freeze",
                )
        self.since += 1
        if a["outcome"] == "inconclusive":
            self.noise += 1
        elif p["role"] == "core":
            self.noise = 0
        self.decision = a["decision"]
        self.rows.append(dict(slug=slug, plan=p, analysis=a))
        self.pending = None
        self.previous = slug

    def load(self):
        legacy = set((M / "legacy.txt").read_text().splitlines())
        paths = {f.parent.name: f for f in G.glob("*/protocol.json")}
        require(legacy <= paths.keys(), "missing legacy history")
        plans = {}
        for slug in paths.keys() - legacy:
            p = read(paths[slug])
            fields(p, "mission previous")
            require(p["previous"] not in plans, "forked ledger")
            plans[p["previous"]] = (slug, p)
        while plans:
            require(self.previous in plans and not self.pending, "disconnected ledger")
            slug, p = plans.pop(self.previous)
            self.plan(p)
            analysis = G / slug / "analysis.json"
            if analysis.exists():
                self.result(slug, read(analysis))
        if self.full:
            require(
                not git("diff", "--name-only", "HEAD", "--", M, G), "uncommitted ledger"
            )
            removed = git(
                "log",
                "--format=",
                "--no-renames",
                "--diff-filter=D",
                "--name-only",
                self.history["commit"] + "..HEAD",
                "--",
                "research/guard/*/protocol.json",
            )
            require(not removed, "removed protocols")
        return self


def run(action, *args):
    book = Ledger(action != "tree").load()
    c = book.c
    summary = dict(
        mission=c["id"],
        objective=c["objective"],
        charter=book.sha,
        previous=book.previous,
        strategy_due=book.due(),
        noise=book.noise,
        downstream=book.downstream,
        pending=book.pending and book.pending["key"],
    )
    if action == "ledger":
        print(
            json.dumps(
                dict(**summary, history=book.history, entries=book.rows),
                ensure_ascii=False,
                indent=2,
            )
        )
        return
    print(json.dumps(summary, ensure_ascii=False), flush=True)
    if action in ("tree", "verify"):
        require(not book.pending, "unfinished protocol")
        return
    if action in ("begin", "check"):
        plan = read(args[0])
        book.plan(plan)
        if action == "check":
            return
    if action == "begin":
        state = read(
            Path(git("rev-parse", "--absolute-git-dir").decode().strip())
            / "research-guard/current.json"
        )
        require(state["objective"] == c["objective"], "wrong campaign objective")
    if action == "init":
        require(len(args) == 1, "init TARGET")
        args = (*args, c["objective"])
    if action in ("begin", "init"):
        require(
            trusted(c, LOCK) == LOCK.read_bytes(),
            "await reviewed adoption on default branch",
        )
    if action in ("review", "publish", "advance"):
        require(not book.pending and book.rows, "missing decision")
        active = read(
            Path(git("rev-parse", "--absolute-git-dir").decode().strip())
            / "research-guard/current.json"
        )["active"]
        row = book.rows[-1]
        path = G / row["slug"]
        require(
            active["path"] == str(path / "protocol.json")
            and row["plan"] == active["plan"]
            and row["analysis"]["contract"].startswith(active["frozen"] + ":"),
            "wrong active protocol",
        )
        if action == "review":
            require(
                Path(args[0]).resolve() == (path / "analysis.json").resolve(),
                "wrong analysis",
            )
    require(
        action
        in (
            "init",
            "status",
            "begin",
            "review",
            "publish",
            "advance",
            "audit",
            "finish",
            "pause",
            "resume",
            "archive",
            "reopen",
            "abandon",
            "recheck",
        ),
        "unknown action",
    )
    guard = ["research-guard"]
    if git("config", "--get", "alias.research-guard", optional=True):
        guard = ["git", "research-guard"]
    raise SystemExit(subprocess.call([*guard, action, *args]))


if __name__ == "__main__":
    try:
        run(*sys.argv[1:])
    except (
        OSError,
        ValueError,
        KeyError,
        IndexError,
        TypeError,
        AttributeError,
    ) as exc:
        sys.exit(f"mission: {exc}")
