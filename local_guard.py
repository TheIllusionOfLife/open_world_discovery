"""Supply local CI evidence to the existing supervisor for this repository only."""

from hashlib import sha256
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
FIELDS = "url,state,isDraft,headRepository,headRefOid,headRefName,baseRefOid,baseRefName,statusCheckRollup,body"


def valid_url(url):
    ci.require(re.fullmatch(re.escape(URL) + r"/pull/[0-9]+", url), "unexpected PR URL")


def validate_pr(pr, unit, *, historical):
    valid_url(pr["url"])
    eligible = (
        pr["state"] in ("OPEN", "MERGED")
        if historical
        else pr["state"] == "OPEN" and pr["isDraft"] is True
    )
    ci.require(
        pr["url"] == unit["url"]
        and eligible
        and (pr["headRepository"] or {}).get("nameWithOwner") == REPO
        and pr["headRefOid"] == unit["head"]
        and pr["headRefName"] == unit["branch"]
        and pr["baseRefOid"] == unit["base_sha"]
        and pr["baseRefName"] == unit["base"],
        "draft, head or base changed",
    )
    pending = False
    for item in pr["statusCheckRollup"]:
        status = item.get("status", "COMPLETED")
        conclusion = item.get("conclusion", item.get("state"))
        if (
            status in ("QUEUED", "IN_PROGRESS", "PENDING", "REQUESTED", "WAITING")
            and conclusion in (None, "")
        ) or item.get("state") in ("PENDING", "EXPECTED"):
            pending = True
            continue
        ci.require(
            status == "COMPLETED" and conclusion in ("SUCCESS", "SKIPPED", "NEUTRAL"),
            "other GitHub check failed",
        )
    # supervisor.drive retries this exact signal. Terminal failures take priority.
    ci.require(not pending, "CI missing, another GitHub check is pending")


def report(sha, proof):
    return (
        f"## Local CI\n\nPassed all {proof['count']} steps on `{sha}`. "
        f"Local receipt SHA-256 `{proof['receipt']}`."
    )


def body_digest(text):
    return sha256(text.replace("\r\n", "\n").rstrip().encode()).hexdigest()


def bind(gate):
    """Only override CI selection in this process. Preserve real PR checks in checks."""
    publish, save, hosted = gate.publish, gate.save, gate.passed
    pending = {}
    migrations = {}
    publishing = {}

    def checked_publish():
        sha = gate.approved(gate.live())["head"]
        # The supervisor's Git subprocess has a shorter timeout than the suite.
        proof = ci.check(sha)
        ci.require(
            gate.head() == sha == proof["identity"]["head"],
            "commit changed during local CI",
        )
        summary = "\n\n" + report(sha, proof)
        original = gate.cmd

        def with_summary(*args):
            if args[:3] in (("gh", "pr", "create"), ("gh", "pr", "edit")):
                args = list(args)
                index = args.index("--body") + 1
                args[index] += summary
                publishing[sha] = proof, body_digest(args[index])
            return original(*args)

        gate.cmd = with_summary
        try:
            return publish()
        finally:
            gate.cmd = original
            publishing.pop(sha, None)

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
        validate_pr(pr, unit, historical=prior is not None)
        if prior is None or "published_ci" in unit:
            ci.require(
                unit.get("published_body_sha256") == body_digest(pr.get("body", "")),
                "published research report changed. Check the reviewed findings.",
            )
        if prior is None:
            proof = ci.verify(sha)
            body = pr.get("body", "").replace("\r\n", "\n").rstrip()
            ci.require(
                unit.get("published_ci") == proof
                and body.splitlines().count("## Local CI") == 1
                and body.endswith("\n\n" + report(sha, proof)),
                "local proof or PR report changed. Repeat publish before advancing.",
            )
            pending[sha] = proof
        elif "verification_mode" not in prior and "local_ci" not in prior:
            # A previously advanced hosted unit can acquire additional evidence
            # at the next normal save. Keep its decision and hosted checks intact.
            saved = dict(pr, statusCheckRollup=prior["checks"])
            ci.require(
                prior["verified"] == sha and hosted(saved, sha, branch, base, workflow),
                "missing prior hosted verification",
            )
            try:
                migrations[prior["url"], sha] = ci.verify(sha)
            except FileNotFoundError as exc:
                raise ValueError(
                    f"Inspect the historical commit before running git research-ci check {sha}"
                ) from exc
        else:
            proof = prior.get("local_ci")
            ci.require(
                prior.get("verification_mode") == "local"
                and proof
                and prior.get("published_ci", proof) == proof
                and ci.verify(sha, historical=proof) == proof,
                "archived local evidence changed",
            )
        return True

    def record(data, event):
        for row in data["records"]:
            proof = migrations.pop((row["url"], row["head"]), None)
            if proof is not None:
                ci.require(
                    ci.verify(row["head"]) == proof, "migration evidence changed"
                )
                row.update(verification_mode="local", local_ci=proof)
        if event == "publish":
            row = data["active"]
            row["published_ci"], row["published_body_sha256"] = publishing.pop(
                row["head"]
            )
        if event == "advance":
            row = data["records"][-1]
            proof = pending.pop(row["head"])
            ci.require(
                ci.verify(row["head"]) == proof == row["published_ci"],
                "local receipt changed during advance",
            )
            row.update(verification_mode="local", local_ci=proof)
        if event == "reopen":
            # The original receipt stays with the invalidated historical copy.
            for key in (
                "verification_mode",
                "local_ci",
                "published_ci",
                "published_body_sha256",
                "verified",
                "checks",
            ):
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
