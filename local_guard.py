"""Supply local CI evidence to the existing supervisor for this repository only."""

import json
import os
from pathlib import Path
import re
import subprocess
import sys

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parent))

import local_offline as ci

REPO = "TheIllusionOfLife/open_world_discovery"
URL = f"https://github.com/{REPO}"
FIELDS = "url,state,isDraft,headRepository,headRefOid,headRefName,baseRefOid,baseRefName,statusCheckRollup"


def valid_url(url):
    ci.require(re.fullmatch(re.escape(URL) + r"/pull/[0-9]+", url), "unexpected PR URL")


def validate_pr(pr, unit):
    valid_url(pr["url"])
    ci.require(
        pr["url"] == unit["url"]
        and pr["state"] == "OPEN"
        and pr["isDraft"] is True
        and (pr["headRepository"] or {}).get("nameWithOwner") == REPO
        and pr["headRefOid"] == unit["head"]
        and pr["headRefName"] == unit["branch"]
        and pr["baseRefOid"] == unit["base_sha"]
        and pr["baseRefName"] == unit["base"],
        "draft, head or base changed",
    )
    for item in pr["statusCheckRollup"]:
        ci.require(
            item.get("status", "COMPLETED") == "COMPLETED"
            and item.get("conclusion", item.get("state"))
            in ("SUCCESS", "SKIPPED", "NEUTRAL"),
            "other GitHub check pending or failed",
        )


def bind(gate):
    """Only override CI selection in this process. Preserve real PR checks in checks."""
    publish, save = gate.publish, gate.save
    pending = {}

    def checked_publish():
        sha = gate.approved(gate.live())["head"]
        # The supervisor's Git subprocess has a shorter timeout than the suite.
        ci.check(sha)
        ci.require(gate.head() == sha, "commit changed during local CI")
        return publish()

    def remote(url):
        valid_url(url)
        return json.loads(gate.cmd("gh", "pr", "view", url, "--json", FIELDS))

    def passed(pr, sha, branch, base, workflow):
        state = gate.live()
        prior = next((r for r in state["records"] if r["url"] == pr["url"]), None)
        unit = prior or state["active"] or {}
        ci.require(
            (sha, branch, base, workflow)
            == (
                unit.get("head"),
                unit.get("branch"),
                unit.get("base"),
                "Offline checks",
            ),
            "wrong research revision",
        )
        validate_pr(pr, unit)
        proof = ci.verify(sha)
        if prior is not None:
            ci.require(
                prior.get("verification_mode") == "local"
                and prior.get("local_ci") == proof,
                "archived local evidence changed",
            )
        else:
            pending[sha] = proof
        return True

    def record(data, event):
        if event == "advance":
            row = data["records"][-1]
            proof = pending.pop(row["head"])
            ci.require(
                ci.verify(row["head"]) == proof, "local receipt changed during advance"
            )
            row.update(verification_mode="local", local_ci=proof)
        if event == "reopen":
            # The original receipt stays with the invalidated historical copy.
            for key in ("verification_mode", "local_ci", "verified", "checks"):
                data["active"].pop(key, None)
        save(data, event)

    gate.publish = checked_publish
    gate.remote = remote
    gate.passed = passed
    gate.save = record


def main(args):
    ci.prepare()
    os.environ["PATH"] = (
        str(Path.home() / ".local/bin") + os.pathsep + os.environ["PATH"]
    )
    sys.path.insert(0, str(Path.home() / ".local/share/research-guard/current"))
    from research_guard import gate, supervisor

    profile = json.loads(supervisor.profile_path().read_text())
    ci.require(
        profile["repo"] == "open_world_discovery"
        and profile["workflow"] == "Offline checks"
        and ci.git("remote", "get-url", "origin")
        in (URL, URL + ".git", f"git@github.com:{REPO}.git"),
        "unexpected project or supervisor profile",
    )
    bind(gate)
    print(gate.dump(supervisor.locked(args)))


if __name__ == "__main__":
    try:
        main(sys.argv[1:])
    except (ValueError, OSError, subprocess.SubprocessError, KeyError) as exc:
        sys.exit(f"Local research verification failed: {exc}")
