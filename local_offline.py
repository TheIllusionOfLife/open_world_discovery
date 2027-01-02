"""Run the pinned offline suite on a Git commit and retain verifiable local logs."""

from concurrent.futures import ThreadPoolExecutor
import fcntl
from hashlib import sha256
import json
import os
from pathlib import Path
import shlex
import subprocess
import sys
import tempfile
import textwrap
import time

GIT = ("git", "--no-replace-objects")
HERE = Path(__file__).resolve().parent
RUNNER = sha256(Path(__file__).read_bytes()).hexdigest()
STEPS = "ci/steps.yml"
LEGACY = ".github/workflows/ci.yml"
PINS = {
    STEPS: "ca6695262d798d47981a2e129e0e02ecfb51fd5d494dcedfbf024824af1d4fbb",
    LEGACY: "69e3471668cd49eacb1b2c2dce5171b8a87bd50457c6d87ff765777f607ab3c2",
}
# Only the history through the merge of #471 and the exact pending #472 head
# may use a GitHub workflow. A descendant must use the local suite.
PRE_MIGRATION = "54c19d5a69d2eea6ffb255c8477da16a4919ca1a"
OPEN_AT_CUTOVER = "64682d06c4306e4c297487cdb14fd5a7f5305a4e"
# All pre-queue suites in the research archive are exact prefixes of #469.
HISTORIC = {
    "db46656304de7c5a984193d445a6c0491a49fa3b27d6fd28c8f944762e2dd4ea": 92,
    "73c55d279dfc77f6fe8d0ef4e3b8c543b1a8d73be90880dcc69e478836a2cb66": 93,
    "2f8ba079be1e011bed3d42bf5a3b5fd6c11b381a8c29b4b686c8c95fb15d99d0": 94,
    "b40bcf6d649cdc8a941928696eab6a1ec0c8205089470932a7893351f61a1024": 95,
    "d73c0578d7ff69e6fb5fc887037bdaa75c82de70128a543d1ae12252b2c5f18a": 96,
    "8f35eeaf5eb34c07646c7658075a79ba8fbd9f27fa72f0352b5dcf4a857abe4d": 97,
    "0538e8268422ca9198a7721f4cc4d7e51aa2ff55bb016ea998bc1b12c0576303": 98,
}


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def git(*args):
    return subprocess.check_output([*GIT, *args], text=True).strip()


def home():
    return (
        Path(git("rev-parse", "--path-format=absolute", "--git-common-dir"))
        / "research-local-ci"
    )


def commit(ref):
    return git("rev-parse", "--verify", "--end-of-options", ref + "^{commit}")


def parse_steps(raw):
    steps = []
    for block in raw.decode().split("      - ")[1:]:
        if "run: " not in block:
            continue
        command = block.split("run: ", 1)[1].strip()
        if command != "uv python install":
            steps.append(textwrap.dedent(command.removeprefix("|")).strip())
    return steps


def commands(raw):
    digest = sha256(raw).hexdigest()
    require(
        digest in PINS.values() or digest in HISTORIC, "review the changed suite first"
    )
    steps = parse_steps(raw)
    require(len(steps) == HISTORIC.get(digest, 99), "unexpected suite structure")
    return steps


def plan(sha):
    path = git("ls-tree", "--name-only", sha, "--", STEPS, LEGACY)
    require(path in PINS, "missing or ambiguous CI definition")
    files = git("ls-tree", "-rz", "--name-only", sha, "--", ".github/workflows")
    require(
        all(
            name == LEGACY or not name.lower().endswith((".yml", ".yaml"))
            for name in files.split("\0")
        ),
        "unexpected GitHub Actions workflow",
    )
    raw = subprocess.check_output([*GIT, "show", f"{sha}:{path}"])
    digest = sha256(raw).hexdigest()
    if path == LEGACY:
        require(digest == PINS[LEGACY] or digest in HISTORIC, "unknown legacy suite")
        require(
            sha == OPEN_AT_CUTOVER
            or subprocess.run(
                [*GIT, "merge-base", "--is-ancestor", sha, PRE_MIGRATION]
            ).returncode
            == 0,
            "new commits must use ci/steps.yml",
        )
    else:
        require(digest == PINS[path], "unexpected CI definition")
        for name in ("local_offline.py", "local_guard.py"):
            require(
                subprocess.check_output([*GIT, "show", f"{sha}:{name}"])
                == (HERE / name).read_bytes(),
                "CI implementation changed. Inspect the commit and repeat the local install.",
            )
    identity = dict(
        head=sha,
        tree=git("rev-parse", sha + "^{tree}"),
        suite=digest,
        runner=RUNNER,
    )
    return identity, commands(raw)


def export(sha, root):
    """Write the actual tracked blobs, without checkout filters or export-ignore."""
    root.mkdir()
    entries = subprocess.check_output([*GIT, "ls-tree", "-rz", "--full-tree", sha])
    with subprocess.Popen(
        [*GIT, "cat-file", "--batch"], stdin=subprocess.PIPE, stdout=subprocess.PIPE
    ) as batch:
        for entry in entries.rstrip(b"\0").split(b"\0"):
            meta, name = entry.split(b"\t", 1)
            mode, kind, oid = meta.split()
            rel = Path(os.fsdecode(name))
            require(
                kind == b"blob"
                and mode in (b"100644", b"100755")
                and not rel.is_absolute()
                and ".." not in rel.parts
                and ".git" not in rel.parts,
                f"unsupported Git entry: {rel}",
            )
            batch.stdin.write(oid + b"\n")
            batch.stdin.flush()
            obj, typ, size = batch.stdout.readline().split()
            require(obj == oid and typ == kind, "wrong Git object")
            data = batch.stdout.read(int(size))
            require(
                len(data) == int(size) and batch.stdout.read(1) == b"\n",
                "incomplete Git object",
            )
            target = root / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            with target.open("xb") as output:
                output.write(data)
            if mode == b"100755":
                target.chmod(0o755)
    require(batch.returncode == 0, "Git export failed")


def execute(root, command, output=None):
    env = {
        key: os.environ[key]
        for key in ("HOME", "PATH", "LANG", "TMPDIR", "USER")
        if key in os.environ
    }
    env.update(UV_OFFLINE="1", GOPROXY="off", GOTOOLCHAIN="local", GOFLAGS="-count=1")
    subprocess.run(
        ["bash", "-eo", "pipefail", "-c", command],
        cwd=root,
        check=True,
        env=env,
        stdin=subprocess.DEVNULL,
        stdout=output,
        stderr=subprocess.STDOUT,
    )


def task(folder, index, command):
    log = (folder / f"{index:03}.log").read_bytes()
    require(log, f"empty log for task {index}")
    return dict(command=command, exit=0, sha256=sha256(log).hexdigest())


def run_suite(root, folder, identity, steps):
    def run(pair):
        index, command = pair
        path = folder / f"{index:03}.log"
        with path.open("xb") as output:
            output.write((command + "\n").encode())
            output.flush()
            execute(root, command, output)
        return task(folder, index, command)

    with ThreadPoolExecutor(max_workers=4) as pool:
        tasks = list(pool.map(run, enumerate(steps, 1)))
    receipt = dict(source="local", identity=identity, tasks=tasks)
    (folder / "receipt.json").write_text(json.dumps(receipt, indent=2) + "\n")


def validate(folder, identity, steps):
    raw = (folder / "receipt.json").read_bytes()
    expected = [task(folder, i, cmd) for i, cmd in enumerate(steps, 1)]
    require(
        expected
        and json.loads(raw) == dict(source="local", identity=identity, tasks=expected),
        "local evidence mismatch",
    )
    return dict(identity=identity, count=len(steps), receipt=sha256(raw).hexdigest())


def location(sha, runner=RUNNER):
    return home() / "receipts" / sha / runner


def verify(sha, *, historical=None):
    if historical is not None:
        # Only the prior ledger may select a historical runner. Never run old code
        # or infer the expected commands from the logs under inspection.
        identity = historical["identity"]
        runner = identity["runner"]
        require(
            identity["head"] == sha
            and identity["tree"] == git("rev-parse", sha + "^{tree}")
            and len(runner) == 64
            and all(c in "0123456789abcdef" for c in runner),
            "historical revision or runner mismatch",
        )
        path = git("ls-tree", "--name-only", sha, "--", STEPS, LEGACY)
        require(path in (STEPS, LEGACY), "missing historical suite")
        raw = subprocess.check_output([*GIT, "show", f"{sha}:{path}"])
        require(
            sha256(raw).hexdigest() == identity["suite"], "historical suite changed"
        )
        if path == STEPS:
            source = subprocess.check_output([*GIT, "show", f"{sha}:local_offline.py"])
            require(sha256(source).hexdigest() == runner, "historical runner changed")
        proof = validate(location(sha, runner), identity, parse_steps(raw))
        require(proof == historical, "historical receipt changed")
        return proof
    identity, steps = plan(sha)
    return validate(location(sha), identity, steps)


def collect(sha):
    identity, steps = plan(sha)
    dest = location(sha)
    dest.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    folder = Path(tempfile.mkdtemp(prefix="attempt-", dir=dest.parent))
    print(f"Checking {sha} in isolation. Logs: {folder}", file=sys.stderr)
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory) / "source"
        export(sha, root)
        execute(
            root,
            "uv --version && uv run python -V && uvx ruff@0.14.2 --version && go version",
        )
        run_suite(root, folder, identity, steps)
        validate(folder, identity, steps)
    folder.rename(dest)


def peak_gb(sha):
    """Reserve large writes only. Include filesystem rounding, scratch and build tools."""
    listing = subprocess.check_output([*GIT, "ls-tree", "-rlz", "--full-tree", sha])
    allocated = 0
    for entry in listing.rstrip(b"\0").split(b"\0"):
        size = int(entry.split(b"\t", 1)[0].split()[-1])
        allocated += ((size + 4095) // 4096) * 4096
    # One direct export, two further copies' worth of scratch, 500 MB for tools.
    estimate = 3 * allocated + 500_000_000
    gb = 1_000_000_000
    return (estimate + gb - 1) // gb if estimate >= gb else 0


def with_storage(cmd):
    """Wait only when the storage tool refused to start the child."""
    busy = "Another large job is running. Retry when it finishes."
    waiting = False
    while True:
        result = subprocess.run(
            cmd, stdout=sys.stderr, stderr=subprocess.PIPE, text=True
        )
        if result.returncode != 75 or result.stderr.strip() != busy:
            print(result.stderr, end="", file=sys.stderr)
            result.check_returncode()
            return
        if not waiting:
            print("Waiting for the shared storage slot", file=sys.stderr)
            waiting = True
        time.sleep(5)


def check(sha):
    if not location(sha).exists():
        home().mkdir(mode=0o700, parents=True, exist_ok=True)
        with (home() / "lock").open("a") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            if not location(sha).exists():
                cmd = [
                    sys.executable,
                    "-I",
                    str(Path(__file__).resolve()),
                    "_collect",
                    sha,
                ]
                storage = Path.home() / ".local/bin/agent-storage"
                reserve = peak_gb(sha) if storage.is_file() else 0
                if reserve:
                    with_storage([str(storage), "run", str(reserve), "--", *cmd])
                else:
                    if storage.is_file():
                        subprocess.run(
                            [storage, "status"], check=True, stdout=sys.stderr
                        )
                    try:
                        subprocess.run(cmd, check=True, stdout=sys.stderr)
                    finally:
                        if storage.is_file():
                            subprocess.run(
                                [storage, "status"], check=True, stdout=sys.stderr
                            )
    result = verify(sha)
    print(f"Local CI passed {result['count']} steps for {sha}", file=sys.stderr)
    return result


def verify_hook(sha):
    """Git may supply an unreviewed tree. Never run its code from a hook."""
    try:
        verify(sha)
    except FileNotFoundError as exc:
        raise ValueError(
            f"Missing local evidence. Inspect the revision before running git research-ci check {sha}"
        ) from exc
    print(f"Local CI verified for {sha}", file=sys.stderr)


def push(lines):
    for line in lines:
        _, sha, ref, _ = line.split()
        if ref.startswith("refs/heads/") and sha.strip("0"):
            verify_hook(sha)


def install():
    """Use the common Git directory so branch changes never replace installed tools."""
    sha = commit("HEAD")
    plan(sha)
    hooks = (("pre-push", "owd-ci-push"), ("post-merge", "owd-ci-main"))
    for hook, _ in hooks:
        # Test actual config discovery without writing any local aliases or hooks.
        listing = git(
            "-c",
            "hook.owd-ci-probe.command=true",
            "-c",
            f"hook.owd-ci-probe.event={hook}",
            "hook",
            "list",
            hook,
        )
        require(
            "owd-ci-probe" in listing.splitlines(), "configurable Git hooks required"
        )
    scripts = ("local_offline.py", "local_guard.py")
    contents = {
        name: subprocess.check_output([*GIT, "show", f"{sha}:{name}"])
        for name in scripts
    }
    folder = home() / "bin" / sha
    folder.mkdir(mode=0o700, parents=True, exist_ok=True)
    for name, data in contents.items():
        path = folder / name
        if not path.exists():
            with path.open("xb") as f:
                f.write(data)
        require(path.read_bytes() == data, "installed program mismatch")
    cli, guard = (
        shlex.join([sys.executable, "-I", str(folder / name)]) for name in scripts
    )
    config = {
        "alias.research-ci": "!" + cli,
        "alias.research-guard": "!" + guard,
        "hook.owd-ci-push.command": cli + " push",
        "hook.owd-ci-push.event": "pre-push",
        "hook.owd-ci-main.command": cli + " merged",
        "hook.owd-ci-main.event": "post-merge",
    }
    for key, value in config.items():
        old = git("config", "--local", "--default", "", "--get", key)
        require(
            not old or old == value or str(home() / "bin") in old,
            f"existing Git setting: {key}",
        )
    for key, value in config.items():
        git("config", "--local", key, value)
    for hook, name in hooks:
        require(
            name in git("hook", "list", hook).splitlines(),
            "Git hook installation failed",
        )
    print("Installed repository-local CI and Research Guard aliases")


def prepare():
    original = git("rev-parse", "--absolute-git-dir")
    os.chdir(git("rev-parse", "--show-toplevel"))
    for key in git("rev-parse", "--local-env-vars").splitlines():
        os.environ.pop(key, None)
    os.environ["GIT_NO_REPLACE_OBJECTS"] = "1"
    require(git("rev-parse", "--absolute-git-dir") == original, "worktree changed")


def main(args):
    prepare()
    action, *refs = args or ["check"]
    if action == "install":
        return install()
    if action == "push":
        return push(sys.stdin)
    if action == "merged":
        if git("branch", "--show-current") == "main":
            verify_hook(commit("HEAD"))
        return
    require(
        len(refs) <= 1 and action in ("status", "check", "verify", "_collect"),
        "expected install, status, check or verify and an optional revision",
    )
    sha = commit(refs[0] if refs else "HEAD")
    if action == "_collect":
        return collect(sha)
    if action == "status" and not location(sha).exists():
        print(f"No local receipt for {sha}")
        return
    proof = check(sha) if action == "check" else verify(sha)
    print(json.dumps(proof | {"directory": str(location(sha))}, indent=2))


if __name__ == "__main__":
    try:
        main(sys.argv[1:])
    except (ValueError, OSError, subprocess.SubprocessError, KeyError) as exc:
        sys.exit(f"Local CI failed: {exc}")
