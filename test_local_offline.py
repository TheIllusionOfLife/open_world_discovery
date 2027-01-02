from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

import local_offline as local


class Offline(unittest.TestCase):
    def test_exact_workflow(self):
        self.assertFalse(Path(".github/workflows/ci.yml").exists())
        raw = Path("ci/steps.yml").read_bytes()
        steps = local.commands(raw)
        # Ordered shell commands extracted from the last hosted workflow.
        self.assertEqual(
            sha256("\0".join(steps).encode()).hexdigest(),
            "9ef0beffa84180e00a8638d29333499102b825e4cca1acc20967f23d77fb5842",
        )
        self.assertEqual(len(steps), 99)
        self.assertEqual(steps[0], "uv run python -m unittest -v")
        self.assertEqual(steps[3], "cd runtime_queue\ngo test -race .\ngo vet ./...")
        self.assertIn("assay_*.py", steps[-1])
        with self.assertRaises(ValueError):
            local.commands(raw + b"\n")

    def test_broken_pipeline_fails(self):
        with self.assertRaises(subprocess.CalledProcessError):
            local.execute(Path.cwd(), "false | true")

    def test_proof_rechecks_every_command_and_log(self):
        with tempfile.TemporaryDirectory() as path:
            folder = Path(path)
            identity = {"head": "a" * 40, "tree": "b" * 40}
            steps = ["true", "echo example"]
            local.run_suite(folder, folder, identity, steps)
            proof = local.validate(folder, identity, steps)
            self.assertEqual(proof["identity"], identity)
            self.assertEqual(proof["count"], 2)
            with self.assertRaises(ValueError):
                local.validate(folder, dict(identity, head="c" * 40), steps)
            with self.assertRaises(ValueError):
                local.validate(folder, identity, list(reversed(steps)))
            receipt = folder / "receipt.json"
            original = receipt.read_bytes()
            for field, value in (("exit", 1), ("command", "echo other")):
                data = json.loads(original)
                data["tasks"][0][field] = value
                receipt.write_text(json.dumps(data))
                with self.assertRaises(ValueError):
                    local.validate(folder, identity, steps)
            receipt.write_bytes(original)
            next(folder.glob("*.log")).write_bytes(b"tampered")
            with self.assertRaises(ValueError):
                local.validate(folder, identity, steps)

    def test_failed_task_cannot_issue_receipt(self):
        with tempfile.TemporaryDirectory() as path:
            folder = Path(path)
            with self.assertRaises(subprocess.CalledProcessError):
                local.run_suite(folder, folder, {}, ["true", "false | true"])
            self.assertFalse((folder / "receipt.json").exists())

    def test_git_hook_environment_cannot_select_the_source_checkout(self):
        with patch.dict(os.environ, GIT_DIR="/unrelated", UV_OFFLINE="0"):
            local.execute(
                Path.cwd(),
                'test -z "${GIT_DIR+x}" && test "$UV_OFFLINE" = 1 && test "$GOPROXY" = off',
            )

    def test_checks_outgoing_commits_not_current_checkout(self):
        zero, a, b = "0" * 40, "a" * 40, "b" * 40
        with (
            patch.object(local, "verify") as verify,
            patch.object(local, "check", side_effect=AssertionError("executed tests")),
        ):
            local.push(
                [
                    f"HEAD {a} refs/heads/one {zero}",
                    f"refs/heads/two {b} refs/heads/two {a}",
                    f"(delete) {zero} refs/heads/old {b}",
                    f"refs/tags/v1 {a} refs/tags/v1 {zero}",
                ]
            )
            self.assertEqual([c.args[0] for c in verify.call_args_list], [a, b])

    def test_unchecked_push_and_merge_do_not_execute_incoming_code(self):
        sha = "a" * 40
        with tempfile.TemporaryDirectory() as path:
            sentinel = Path(path) / "outside"
            with (
                patch.object(local, "prepare"),
                patch.object(local, "commit", return_value=sha),
                patch.object(local, "git", return_value="main"),
                patch.object(local, "verify", side_effect=FileNotFoundError()),
                patch.object(local, "check", side_effect=lambda _: sentinel.touch()),
            ):
                for event in ("push", "merged"):
                    with self.subTest(event=event):
                        try:
                            if event == "push":
                                local.push([f"HEAD {sha} refs/heads/test {'0' * 40}"])
                            else:
                                local.main(["merged"])
                        except ValueError as exc:
                            self.assertIn(f"git research-ci check {sha}", str(exc))
                        else:
                            self.fail("hook accepted an unchecked revision")
                        self.assertFalse(sentinel.exists())

    def test_missing_configurable_hook_support_never_writes_config(self):
        from contextlib import chdir

        real = local.git

        def unsupported(*args):
            if "hook" in args and "list" in args:
                raise subprocess.CalledProcessError(129, args)
            return real(*args)

        files = {
            name: Path(name).read_bytes()
            for name in (local.STEPS, "local_offline.py", "local_guard.py")
        }
        with (
            tempfile.TemporaryDirectory() as path,
            chdir(path),
            patch.dict(
                os.environ, GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull
            ),
        ):
            real("init", "-q")
            for name, content in files.items():
                Path(name).parent.mkdir(parents=True, exist_ok=True)
                Path(name).write_bytes(content)
            real("add", ".")
            real(
                "-c",
                "user.name=Test",
                "-c",
                "user.email=test@example.org",
                "commit",
                "-qm",
                "local suite",
            )
            original = real("config", "--local", "--list")
            with patch.object(local, "git", side_effect=unsupported):
                with self.assertRaises((ValueError, subprocess.CalledProcessError)):
                    local.install()
            self.assertEqual(real("config", "--local", "--list"), original)

    def test_export_includes_files_excluded_from_git_archive(self):
        with tempfile.TemporaryDirectory() as path:
            repo = Path(path) / "repo"
            repo.mkdir()
            root = Path(path) / "export"
            with patch.dict(
                os.environ, GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull
            ):
                from contextlib import chdir

                with chdir(repo):
                    local.git("init", "-q")
                    Path(".gitattributes").write_text("test.py export-ignore\n")
                    Path("test.py").write_text("assert False")
                    local.git("add", ".")
                    local.git(
                        "-c",
                        "user.name=Test",
                        "-c",
                        "user.email=test@example.org",
                        "commit",
                        "-qm",
                        "Initial",
                    )
                    Path("test.py").write_text("uncommitted")
                    local.export(local.git("rev-parse", "HEAD"), root)
            self.assertEqual((root / "test.py").read_text(), "assert False")

    @patch("local_offline.subprocess.run")
    def test_only_storage_contention_is_retried(self, run):
        busy = "Another large job is running. Retry when it finishes.\n"
        run.side_effect = [
            subprocess.CompletedProcess([], 75, stderr=busy),
            subprocess.CompletedProcess([], 0, stderr=""),
        ]
        with patch("time.sleep") as wait:
            local.with_storage(["agent-storage", "run", "2", "--", "test"])
            self.assertEqual(run.call_count, 2)
            wait.assert_called_once()

    def test_storage_deferral_and_real_test_failure_are_final(self):
        for status, error in [
            (75, "Deferred: low storage"),
            (1, "test failed"),
            (
                75,
                "Starting with space\nAnother large job is running. Retry when it finishes.",
            ),
        ]:
            result = subprocess.CompletedProcess([], status, stderr=error)
            with patch("local_offline.subprocess.run", return_value=result) as run:
                with self.assertRaises(subprocess.CalledProcessError):
                    local.with_storage(["agent-storage"])
                run.assert_called_once()

    def test_small_suite_reports_space_without_blocking_heavy_writes(self):
        listing = b"100644 blob abc 120168202\ttracked\0"
        with patch("local_offline.subprocess.check_output", return_value=listing):
            self.assertEqual(local.peak_gb("a" * 40), 0)

    def test_larger_trees_reserve_rounded_peak_including_work_files(self):
        listing = b"100644 blob abc 300000000\ttable\0" * 2
        with patch("local_offline.subprocess.check_output", return_value=listing):
            self.assertEqual(local.peak_gb("a" * 40), 3)

    def test_audit_verifies_original_runner_after_upgrade(self):
        with tempfile.TemporaryDirectory() as path:
            head = "a" * 40
            base = Path(path)
            old = sha256(b"first implementation").hexdigest()
            manifest = b"steps:\n      - run: true\n"
            identity = dict(
                head=head, tree="b" * 40, suite=sha256(manifest).hexdigest(), runner=old
            )
            archive = base / "receipts" / head / old
            archive.mkdir(parents=True)
            local.run_suite(archive, archive, identity, ["true"])
            proof = local.validate(archive, identity, ["true"])
            with (
                patch.object(local, "home", return_value=base),
                patch.object(
                    local,
                    "git",
                    side_effect=lambda cmd, *_: local.STEPS
                    if cmd == "ls-tree"
                    else identity["tree"],
                ),
                patch(
                    "local_offline.subprocess.check_output",
                    side_effect=lambda argv: manifest
                    if argv[-1].endswith(local.STEPS)
                    else b"first implementation",
                ),
            ):
                with self.assertRaises(ValueError):
                    local.verify(head)
                self.assertEqual(local.verify(head, historical=proof), proof)
                (archive / "001.log").write_text("altered")
                with self.assertRaises(ValueError):
                    local.verify(head, historical=proof)

    def legacy_manifest(self):
        # Reconstruct the exact prior bytes without needing .git inside the export.
        header = b"""name: Offline checks
on:
  pull_request:
  push:
    branches: [main]
permissions:
  contents: read
jobs:
  verify:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: astral-sh/setup-uv@v6
        with:
          version: "0.11.7"
      - run: uv python install
"""
        raw = Path("ci/steps.yml").read_bytes().removeprefix(b"steps:\n")
        return header + raw

    def test_pre_queue_manifest_from_pr_469(self):
        raw = self.legacy_manifest()
        start = raw.index(b"      - name: Check local Ollama")
        end = raw.index(b"      - name: Reproduce the original pilot")
        old = raw[:start] + raw[end:]
        self.assertEqual(
            sha256(old).hexdigest(),
            "0538e8268422ca9198a7721f4cc4d7e51aa2ff55bb016ea998bc1b12c0576303",
        )
        steps = local.commands(old)
        self.assertEqual(len(steps), 98)
        self.assertEqual(
            steps[3],
            "uv run python audit.py evidence/v1 | diff - evidence/v1/audit.json",
        )
        self.assertIn("assay_*.py", steps[-1])
        with self.assertRaises(ValueError):
            local.commands(old + b"\n")

    def test_legacy_workflow_is_read_only_history(self):
        from contextlib import chdir

        manifest = self.legacy_manifest()
        self.assertEqual(sha256(manifest).hexdigest(), local.PINS[local.LEGACY])
        with (
            tempfile.TemporaryDirectory() as path,
            chdir(path),
            patch.dict(
                os.environ, GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull
            ),
        ):
            local.git("init", "-q")
            local.git("config", "user.name", "Test")
            local.git("config", "user.email", "test@example.org")
            old = Path(local.LEGACY)
            old.parent.mkdir(parents=True)
            old.write_bytes(manifest)
            local.git("add", ".")
            local.git("commit", "-qm", "pre-migration main")
            initial = local.commit("HEAD")
            with patch.object(local, "PRE_MIGRATION", initial):
                self.assertEqual(len(local.plan(initial)[1]), 99)
                local.git("commit", "--allow-empty", "-qm", "retained old workflow")
                with self.assertRaises(ValueError):
                    local.plan(local.commit("HEAD"))

    def test_alternate_action_filename_cannot_coexist_with_local_suite(self):
        from contextlib import chdir

        files = {
            name: Path(name).read_bytes()
            for name in (local.STEPS, "local_offline.py", "local_guard.py")
        }
        with (
            tempfile.TemporaryDirectory() as path,
            chdir(path),
            patch.dict(
                os.environ, GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull
            ),
        ):
            local.git("init", "-q")
            for name, content in files.items():
                Path(name).parent.mkdir(parents=True, exist_ok=True)
                Path(name).write_bytes(content)
            other = Path(".github/workflows/second.yaml")
            other.parent.mkdir(parents=True)
            other.write_text("on: push")
            local.git("add", ".")
            local.git(
                "-c",
                "user.name=Test",
                "-c",
                "user.email=test@example.org",
                "commit",
                "-qm",
                "other action",
            )
            with self.assertRaises(ValueError):
                local.plan(local.commit("HEAD"))
