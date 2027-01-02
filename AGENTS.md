## Local CI

- Keep GitHub pushes, draft PRs, independent review and authorized merges. Run CI on
  the Mac for this repository, without GitHub Actions or synthetic GitHub statuses.
  See [local CI](ci/README.md) for installation, recovery and prerequisites.
- Inspect the final commit before explicitly running `git research-ci check <SHA>`.
  The suite runs as the local user. Git hooks only verify existing evidence and
  never launch code from incoming or outgoing commits. A missing or damaged
  receipt for any outgoing branch tip blocks push. Record local results in the PR.
- Use the mission commands below for research. They select `git research-guard`
  when the local provider is installed. Confirm both aliases before starting.
  Match the PR head, base and independent review to the reviewed revisions.
  Verify the local receipt with `git research-ci verify <PR-head-SHA>`. Do not wait
  for an Actions job. Preserve unrelated checks and resolve review findings.
- After an authorized GitHub merge, inspect the merge commit, run
  `git research-ci check <merge-SHA>` and fast-forward local main. Verify the
  receipt before reporting success. Never use a PR receipt for a merge.

## Sequential research

Issue #463. Test whether a live LLM repeatedly escapes measured solo plateaus through interaction with other agents, humans or its environment. Require headroom, matched budgets and unseen validation. Judge transfer after withdrawal separately.

- Read [the charter](mission/charter.json), [evidence](mission/history.json) and
  [review checklist](mission/README.md). Run `git status -sb`,
  `python3 mission/gate.py status` and `python3 mission/gate.py ledger`.
  For new authorized campaigns use `python3 mission/gate.py` in place of the
  supervisor command below. It delegates to the installed supervisor. Use
  `init N` with the charter objective supplied automatically. Check one plan
  before begin, verify the decision before review and publish only as authorized.
  Keep existing campaigns on their original worktrees. Never infer approval
  from the last study's next field.
- Read [the current roadmap](research/plateau_ja.md) and #463 including replies.
  State in each plan, report and PR which uncertainty about repeated escape it reduces.
  Use live model proposals. Predefine a stall window, material improvement, an attainable
  better solution and execution checks. Exclude truncation, parse and server failures
  from plateau evidence. Keep all attempts in the cost and failure record.
- Freeze the stalled history before branching. Compare extra solo effort and fresh
  starts first. For interaction separate actual replies from scripts, passive replay,
  extra observations and self-critique. Seal scoring answers from all parties. Charge
  both sides. Respect permissions and consent for outside contact.
- If no usable stalls remain, stop that test and reassess. Test repeated rescue only
  after a new stall, against one intervention and continued solo work. Report the
  overall outcome and conditional gains separately. Use fixed policies only when
  necessary for the next live test. Keep old protocols and their original decisions.

- For an authorized series of experiments, read the issue and replies, then use
  `$scientific-research` and `research-guard status` before branching. Initialize
  once with the requested target and objective. Resume the existing ledger after interruption.
  Scope each PR to one falsifiable hypothesis. Freeze predictions, alternatives, controls,
  evaluation units, split, budget and rejection conditions before measuring.
- Keep data preparation, scoring, planned controls, replay and reporting together with their
  hypothesis. Count a well-tested negative finding. Do not count a stage as a discovery.
  Choose only the next test after interpreting the result and its counterfactual.
- Require reproducible evidence, `$scientific-review`, a matching draft PR and successful
  checks for that exact commit before advancing. Audit after multiples of 3 or 5 and at
  the target. Reopen the first affected unit on drift. Preserve all invalidated history.
  Report verified units, PR count, unresolved work and impact on the objective separately.
- `.research-guard.json` describes the local supervisor profile. Where the supervisor is
  unavailable, disclose this and keep an equivalent manual record with independent review.
  Never claim automated verification without receipts. Questions and plans stay read-only.
