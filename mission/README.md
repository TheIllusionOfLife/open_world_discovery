# Mission gate · v0.1

Read [the constitution](charter.json), [historical evidence](history.json), [the roadmap](../research/plateau_ja.md) and [issue #463](https://github.com/TheIllusionOfLife/open_world_discovery/issues/463) including replies. These local snapshots work offline. Treat the last plan and its `next` as leads. Assess repeated escape separately from skill retention after withdrawal.

## Offline review

With a full clone, run `python3 mission/gate.py verify` and `python3 mission/gate.py ledger` from the project root. These read local files and Git history without running experiments or requiring the supervisor. The adapter is included here and pinned by content in [release.json](release.json) and [lock.json](lock.json).

The examples illustrate the record format. Replace all placeholders, thresholds, commands and decisions before use. A passing structural check cannot validate their scientific content. Publish only shareable data and links. Exclude credentials, private communications, identifiable participant information and raw service errors.

## One decision at a time

Run from the project root with Python 3.12 and full Git history. Use these commands in place of the corresponding research-guard commands. Keep the installed skills, project budget, model calibration and independent review requirements. No command here authorizes experiments, contact, publication or merging.

1. Run `git status -sb`, `python3 mission/gate.py status` and `python3 mission/gate.py ledger`. Check the underlying guard action too. Resume older campaigns in their original worktrees under their frozen rules. Never reset a campaign to clear an objection. Only after adoption and explicit authorization, start a **new** campaign with `python3 mission/gate.py init N` for the requested scope. The wrapper supplies the charter objective.
2. Copy [plan.json](plan.json) outside the checkout. Replace every example including commands. Enter the mission ID, charter SHA-256 and previous slug printed by status. Use a unique key and slug. Source is a full ancestor commit plus a repository path, e.g. the history commit and one finding path joined by a colon. Give the strongest rival, two options considered, matched total cost, controls, protected confirmation data, uncertainty thresholds and three different decisions. Explain how this changes a mission uncertainty. Keep the supervisor's literal basis when required. Justify divergence independently in advance_mission and strategy. Inspect both trusted command arrays.
3. Run `python3 mission/gate.py check /absolute/plan.json`, then `python3 mission/gate.py begin /absolute/plan.json codex/slug`. Only a real supervisor freeze permits measurement. Check the committed protocol before opening evaluation data. Follow TDD and the project's existing evidence format.
4. Copy [analysis.json](analysis.json) to `research/guard/slug/analysis.json`. Replace synthetic values. Point contract to the exact protocol commit and path, evidence to the tracked replay target. Commit together with results. Use `negative` when a valid bound excludes the prediction, even with a small positive estimate. Use `inconclusive` for noisy, missing, invalid or ceiling-limited contrasts. Record costs, uncertainty and which rival survived. Exploratory work remains inconclusive. Decision is continue, review, pivot or stop. Name one justified next question or stop.
5. Run `python3 mission/gate.py verify` then `python3 mission/gate.py review research/guard/slug/analysis.json`. Resolve objections. When authorized, use `python3 mission/gate.py publish`. Check the draft contains the question and full analysis with frozen contract pointer. Require exact-head receipts before `python3 mission/gate.py advance`. Keep supervisor audits at 3/5 and target, reopens, and finish. Never count this ledger as verified research credit.

## Strategic checkpoint

After five decisions across campaigns, or earlier for recurring failures, drift, cost or declining returns, obtain a separate review **before** another begin. Put [strategy.json](strategy.json) under the next plan's strategy key. Use the previous slug and proposed key. The independent reader must inspect the charter, history anchors, whole ledger, earlier reports, failed routes, strongest alternative and costs. Cite their separate committed review or exact GitHub review/comment permalink. Record what would change the decision. A long study can call a checkpoint at an interpretive milestone without creating another unit. A stop remains in the analysis with no successor required.

Three inconclusives pause the route. Only a reviewed pivot or explicit restart (resume) can clear it. A changed core route also requires a pivot. Use a separate proposal under mission/proposals/ and obtain explicit approval from the human repository owner. On the reviewed default branch store mission/approvals/KEY.json with owner, mission, previous, key, route, action (pivot or resume), and record (distinct approval permalink). For stacked work arrange approval on the base, preserving the verified stack. If that is impossible, pause and reconcile under the supervisor. No implicit override from a model vote.

Bounded support uses role support, a listed support route, necessity, positive integer cap, unit_cost and downstream (a core route). The next test must address that route. Report actual spend. Stop for review if the cap is exhausted. Pure tooling, replication or diagnostics belong with their parent, without a new hypothesis receipt. A separately falsifiable support hypothesis still goes through intake. Never rename rejected work.

## Reviewer checklist

- [ ] Read the original question and primary reports. Could the result change the decision even if negative? Check that the declared route matches what actually varies and what is measured.
- [ ] Inspect chronology, leakage, matched cost, independent units, floor, ceiling, diminishing returns and missing data. Check the counterfactual. Reject post-hoc threshold changes and repeated proxy tuning.
- [ ] Reconcile unique claims with guard receipts, exact commits and review objections. Distinguish replay, independent reproduction, novelty and practical importance. Review the history outside this campaign. Require one next decision with rationale.
- [ ] Verify reviewer identity, authority and contents of linked approvals separately. Never approve your own work. Challenge a weak independent vote. Use REVISE or reopen on failure. Only the human repository owner may approve charter or gate changes. Keep a separate proposal, human decision and reviewed version transition.
- [ ] Use completed for an ordinary result. Independently confirmed requires a separately adopted mission/confirmations/KEY.json with the same scope fields, action confirmation, a human decision, reviewer and independent_data commit/path. Prefer a new replication record. Never upgrade old decisions in place. Novelty needs a separate human prior-art assessment.

The test-suite command `tree` checks local structure even in shallow archives. Full verify checks Git chronology, local origin pins and scope. Neither proves scientific meaning, identity, external approvals or absence of unrecorded work. The original executable can bypass preflight. Reject any such work in review. No global hooks are installed.
