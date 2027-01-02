"""Exercise the CI provider without a GitHub connection or a live campaign."""

from copy import deepcopy
from hashlib import sha256
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

import local_guard as guard


class LocalGuard(unittest.TestCase):
    def setUp(self):
        self.sha = "a" * 40
        self.pr = dict(
            url="https://github.com/TheIllusionOfLife/open_world_discovery/pull/1",
            isDraft=True,
            state="OPEN",
            headRepository={"nameWithOwner": "TheIllusionOfLife/open_world_discovery"},
            headRefOid=self.sha,
            headRefName="codex/study",
            baseRefName="main",
            baseRefOid="b" * 40,
            statusCheckRollup=[],
        )
        self.unit = dict(
            url=self.pr["url"],
            head=self.sha,
            branch="codex/study",
            base="main",
            base_sha=self.pr["baseRefOid"],
        )
        self.state = dict(active=self.unit, records=[])
        self.gh = Mock(return_value=self.unit["url"])
        self.operation = "create"

        def publish():
            url = self.gate.cmd("gh", "pr", self.operation, "--body", "original report")
            self.gate.save(self.state, "publish")
            return url

        self.gate = SimpleNamespace(
            cmd=self.gh,
            passed=lambda pr, *_: any(
                c.get("workflowName") == "Offline checks"
                and c.get("conclusion") == "SUCCESS"
                for c in pr["statusCheckRollup"]
            ),
            head=lambda: self.sha,
            live=lambda: self.state,
            approved=lambda s: s["active"],
            publish=publish,
            save=Mock(),
        )
        self.proof = self.enterContext(
            patch.object(
                guard.ci, "verify", return_value={"receipt": "test", "count": 99}
            )
        )
        guard.bind(self.gate)

    def passed(self, **kwargs):
        return self.gate.passed(
            dict(self.pr, **kwargs), self.sha, "codex/study", "main", "Offline checks"
        )

    def publish_valid(self):
        proof = dict(identity=dict(head=self.sha), count=99, receipt="c" * 64)
        with patch.object(guard.ci, "check", return_value=proof):
            self.gate.publish()
        self.pr["body"] = self.gh.call_args.args[-1]
        self.proof.return_value = proof
        self.assertTrue(self.passed())
        self.proof.reset_mock()

    def test_prepublish_failure_never_pushes(self):
        with patch.object(guard.ci, "check", side_effect=ValueError("failed")):
            with self.assertRaises(ValueError):
                self.gate.publish()

    def test_no_hosted_check_can_replace_the_local_receipt(self):
        self.publish_valid()
        self.proof.side_effect = ValueError("missing")
        green = dict(workflowName="Offline checks", name="verify", conclusion="SUCCESS")
        with self.assertRaisesRegex(ValueError, "^missing$"):
            self.passed(statusCheckRollup=[green])
        self.proof.assert_called_once_with(self.sha)

    def test_closed_fork_moved_base_and_other_failures_block(self):
        self.publish_valid()
        for change in (
            dict(isDraft=False),
            dict(state="MERGED", isDraft=False),
            dict(state="CLOSED"),
            dict(headRepository={"nameWithOwner": "other/repo"}),
            dict(baseRefOid="c" * 40),
            dict(headRefOid="d" * 40),
            dict(baseRefName="elsewhere"),
            dict(headRefName="elsewhere"),
            dict(statusCheckRollup=[dict(status="QUEUED")]),
            dict(statusCheckRollup=[dict(state="FAILURE")]),
        ):
            with self.subTest(change=change), self.assertRaises(ValueError):
                self.passed(**change)
        self.proof.assert_not_called()

    def test_only_pending_checks_trigger_the_supervisors_polling_signal(self):
        self.publish_valid()
        green = dict(status="COMPLETED", conclusion="SUCCESS")
        for pending in (
            dict(status="QUEUED"),
            dict(status="IN_PROGRESS", conclusion=None),
            dict(status="IN_PROGRESS", conclusion=""),
            dict(state="PENDING"),
            dict(state="EXPECTED"),
        ):
            with self.subTest(pending=pending):
                with self.assertRaisesRegex(ValueError, "CI missing"):
                    self.passed(statusCheckRollup=[green, pending])
                self.assertTrue(self.passed(statusCheckRollup=[green, green]))
        for failed in (
            dict(state="FAILURE"),
            dict(status="COMPLETED", conclusion="CANCELLED"),
        ):
            with self.subTest(failed=failed), self.assertRaises(ValueError) as failure:
                self.passed(statusCheckRollup=[dict(status="QUEUED"), failed])
            self.assertNotIn("CI missing", str(failure.exception))

    def test_advance_and_audit_keep_local_and_remote_evidence_distinct(self):
        self.unit["published_ci"] = deepcopy(self.proof.return_value)
        self.pr["body"] = (
            f"original report\n\n## Local CI\n\nPassed all 99 steps on `{self.sha}`. Local receipt SHA-256 `test`."
        )
        self.unit["published_body_sha256"] = sha256(
            self.pr["body"].encode()
        ).hexdigest()
        self.assertTrue(self.passed())
        self.unit.update(verified=self.sha, checks=[])
        self.state.update(active=None, records=[self.unit])
        self.gate.save(self.state, "advance")
        self.assertEqual(self.unit["verification_mode"], "local")
        self.assertEqual(self.unit["local_ci"], self.proof.return_value)
        self.assertEqual(self.unit["checks"], [])
        self.assertTrue(self.passed())
        self.proof.return_value = {"receipt": "different"}
        with self.assertRaises(ValueError):
            self.passed()
        del self.unit["local_ci"]
        with self.assertRaises(ValueError):
            self.passed()

    def test_reopened_unit_drops_only_its_active_receipt(self):
        self.unit.update(
            verified=self.sha, local_ci={}, verification_mode="local", checks=[]
        )
        original = deepcopy(self.unit)
        self.state["discarded"] = [original]
        self.gate.save(self.state, "reopen")
        self.assertNotIn("local_ci", self.unit)
        self.assertNotIn("verified", self.unit)
        self.assertIn("local_ci", original)

    def test_create_and_edit_publish_fresh_local_proof(self):
        for operation, receipt in (("create", "c" * 64), ("edit", "d" * 64)):
            self.operation = operation
            proof = dict(identity=dict(head=self.sha), count=99, receipt=receipt)
            with patch.object(guard.ci, "check", return_value=proof):
                self.assertEqual(self.gate.publish(), self.unit["url"])
            args = self.gh.call_args.args
            self.assertEqual(args[:3], ("gh", "pr", operation))
            body = args[args.index("--body") + 1]
            for expected in ("original report", "Local CI", self.sha, receipt, "99"):
                self.assertIn(expected, body)
            self.assertIs(self.gate.cmd, self.gh)

    def test_preserve_pre_migration_checks_through_intake_and_audit(self):
        hosted = [
            dict(
                workflowName="Offline checks",
                name="verify",
                status="COMPLETED",
                conclusion="SUCCESS",
            )
        ]
        self.unit.update(verified=self.sha, checks=deepcopy(hosted))
        self.state.update(active=None, records=[self.unit])
        with patch.object(guard.ci, "check") as check:
            self.assertTrue(self.passed(statusCheckRollup=hosted))
            self.proof.assert_called_once_with(self.sha)
            self.gate.save(self.state, "intake")
            self.assertTrue(self.passed(statusCheckRollup=hosted))
            self.gate.save(self.state, "checkpoint")
            check.assert_not_called()
        self.assertEqual(self.unit["checks"], hosted)
        self.assertEqual(self.unit["local_ci"], self.proof.return_value)
        self.proof.assert_called_with(self.sha, historical=self.unit["local_ci"])

    def test_a_missing_previous_result_cannot_be_migrated(self):
        self.unit.update(verified=self.sha, checks=[])
        self.state.update(active=None, records=[self.unit])
        with self.assertRaises(ValueError):
            self.passed()

    def test_hosted_verification_cannot_trigger_local_test_execution(self):
        old = dict(workflowName="Offline checks", name="verify", conclusion="SUCCESS")
        self.unit.update(verified=self.sha, checks=[old])
        self.state.update(active=None, records=[self.unit])
        self.proof.side_effect = FileNotFoundError("missing local evidence")
        with patch.object(guard.ci, "check") as check:
            with self.assertRaisesRegex(
                ValueError, f"git research-ci check {self.sha}"
            ):
                self.passed(state="MERGED", isDraft=False)
            check.assert_not_called()
            self.proof.assert_called_once_with(self.sha)
            self.gate.save(self.state, "intake")
        self.assertNotIn("local_ci", self.unit)

    def test_migration_does_not_need_a_hosted_rerun_after_expiry(self):
        saved = [
            dict(
                workflowName="Offline checks",
                name="verify",
                status="COMPLETED",
                conclusion="SUCCESS",
            )
        ]
        self.unit.update(verified=self.sha, checks=deepcopy(saved))
        self.state.update(active=None, records=[self.unit])
        with patch.object(guard.ci, "check") as check:
            self.assertTrue(self.passed(statusCheckRollup=[]))
            self.gate.save(self.state, "finish")
            check.assert_not_called()
        self.assertEqual(self.unit["checks"], saved)
        self.assertEqual(self.unit["local_ci"], self.proof.return_value)

    def test_merged_historical_record_can_migrate_and_be_audited(self):
        hosted = [
            dict(
                workflowName="Offline checks",
                name="verify",
                status="COMPLETED",
                conclusion="SUCCESS",
            )
        ]
        self.unit.update(verified=self.sha, checks=hosted)
        self.state.update(active=None, records=[self.unit])
        with patch.object(guard.ci, "check") as check:
            self.assertTrue(self.passed(state="MERGED", isDraft=False))
            self.gate.save(self.state, "intake")
            check.assert_not_called()
        self.assertTrue(self.passed(state="MERGED", isDraft=False))
        self.assertTrue(self.passed(state="OPEN", isDraft=False))
        for change in (
            dict(state="CLOSED"),
            dict(state="MERGED", headRefOid="f" * 40),
            dict(state="MERGED", baseRefOid="f" * 40),
        ):
            with self.assertRaises(ValueError):
                self.passed(**change)

    def test_advance_rejects_new_proof_for_the_same_published_sha(self):
        original = dict(identity=dict(head=self.sha), count=99, receipt="c" * 64)
        with patch.object(guard.ci, "check", return_value=original):
            self.gate.publish()
        body = self.gh.call_args.args[-1]
        self.proof.return_value = dict(original, receipt="d" * 64)
        with self.assertRaises(ValueError):
            self.passed(body=body)
        self.assertEqual(self.unit["published_ci"], original)
        self.proof.return_value = original
        with self.assertRaises(ValueError):
            self.passed(body="removed receipt")
        self.assertTrue(self.passed(body=body))

    def test_result_and_count_must_match_the_published_block(self):
        proof = dict(identity=dict(head=self.sha), count=99, receipt="e" * 64)
        with patch.object(guard.ci, "check", return_value=proof):
            self.gate.publish()
        report = self.gh.call_args.args[-1]
        self.proof.return_value = proof
        self.assertTrue(self.passed(body=report))
        for change in ("Passed all 98 steps", "Failed 20 steps"):
            with self.subTest(change=change), self.assertRaises(ValueError):
                self.passed(body=report.replace("Passed all 99 steps", change))

    def test_findings_cannot_change_while_ci_block_stays_intact(self):
        proof = dict(identity=dict(head=self.sha), count=99, receipt="e" * 64)
        with patch.object(guard.ci, "check", return_value=proof):
            self.gate.publish()
        body = self.gh.call_args.args[-1]
        self.proof.return_value = proof
        self.assertTrue(self.passed(body=body.replace("\n", "\r\n") + "\n"))
        with self.assertRaises(ValueError):
            self.passed(body=body.replace("original report", "changed conclusions"))
