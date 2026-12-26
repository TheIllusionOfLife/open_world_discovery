"""Run the reviewed Offline checks commands against an isolated export of HEAD."""

from concurrent.futures import ThreadPoolExecutor, as_completed
from hashlib import sha256
from pathlib import Path
import subprocess
import tempfile
import textwrap


def commands(raw):
    # This parser deliberately accepts only the reviewed workflow revision.
    if (
        sha256(raw).hexdigest()
        != "0538e8268422ca9198a7721f4cc4d7e51aa2ff55bb016ea998bc1b12c0576303"
    ):
        raise ValueError("Review workflow changes before executing them locally")
    steps = []
    for block in raw.decode().split("      - ")[1:]:
        if "run: " not in block:
            continue
        command = block.split("run: ", 1)[1].strip()
        if command != "uv python install":
            steps.append(textwrap.dedent(command.removeprefix("|")).strip())
    if len(steps) != 98:
        raise ValueError("Unexpected workflow structure")
    return steps


def execute(root, command):
    subprocess.run(["bash", "-eo", "pipefail", "-c", command], cwd=root, check=True)


def main():
    sha = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
    with tempfile.TemporaryDirectory() as folder:
        root = Path(folder)
        with tempfile.TemporaryFile() as archive:
            subprocess.run(["git", "archive", sha], stdout=archive, check=True)
            archive.seek(0)
            subprocess.run(["tar", "-xf", "-"], stdin=archive, cwd=root, check=True)
        steps = commands((root / ".github/workflows/ci.yml").read_bytes())
        print("Offline checks", sha, flush=True)
        execute(root, "uv --version && uv run python -V")
        with ThreadPoolExecutor(max_workers=4) as pool:
            tasks = {pool.submit(execute, root, c): i for i, c in enumerate(steps, 1)}
            for task in as_completed(tasks):
                task.result()
                print("passed step", tasks[task], flush=True)
        print(f"PASS {len(steps)}/98 {sha}", flush=True)


if __name__ == "__main__":
    main()
