# Code Delivery Guide

This guide explains how to take work from start to merge and closeout. Keep it simple: **avoid unnecessary branches and busywork, respect safety boundaries, and stop to ask when a decision belongs to the user.**

## Pick the right path first

| Situation | What to do |
| --- | --- |
| Small fix, optimization, or maintenance within settled design (including directly assigned Issues) | Proceed directly once authorized: edit, verify, commit. No mandatory independent review, Proposal, Plan, or Flow Graph node. |
| Approved Proposal (`direct` or `plan`), or a regular-project Issue the user puts on a Plan | Follow the 5 steps below with independent implementation review and a Flow Graph node. |
| **Blocking issue found during acceptance** (bug, UX flaw, missing scaffolding, broken dev script) | **Fix it in place in the current worktree** — do not spin up a second worktree (see [Fixing issues found during acceptance](#4-fixing-issues-found-during-acceptance)). |

> Governed docs always follow format and sync gates regardless of review. Releases and deployments follow each project's own rules.

## Main flow (Proposal / Plan work)

### 1. Register and prepare a worktree

- Verify authorization and prerequisites (a Plan must pass review or be explicitly skipped, then be approved by the user).
- Create a `pending` node when queueing for implementation (never register drafts; reuse an existing node). Use the real Proposal or Issue locator as `source` (Plans use their `Source`), immutable once set. `direct` has no `planIds`; Plans on one node must be approved, same project, same source, sharing workspace, review, acceptance, and delivery.
- Isolate by default (`git-worktrees` for regular projects; `ontology-evolution` Git guidance for the ontology from the registered space branch). Edit the main checkout directly only when explicitly authorized. Keep the approved project Proposal in the worktree baseline.
- Record `targetBranch` and the actual `worktree`, then set `implementing`. See [Commands](commands.md) for syntax; `--confirm` is a write flag, not user authorization.

### 2. Implement and verify

- Implement, verify, and sync affected present-state docs and rules via `df-implement`. The coordinator checks edits and evidence before ticking tasks.
- Commit what will be reviewed. Reuse passing results when content and environment still match; run only missing, affected, untrusted, or clean-candidate-required checks. Report actual commands and results — do not invent extra gates.
- Record `reviewCommit` and set `validating` (use a null commit only when there is genuinely no change).

### 3. Independent implementation review

- Hand over the full delivery baseline, exact `reviewCommit`, authorization source, and per-check evidence after the user confirms the reviewer. Do not merge or close before review completes (only pre-implementation Proposal/Plan review may be `Review: SKIPPED` with explicit consent).
- The reviewer writes the verdict and latest round directly into the owning Proposal or Plan:
  - **Blocker**: fix and verify;
  - **Warning**: fix and verify, or obtain explicit user acceptance.
- Once resolved, record `reviewResult.status=passed` while keeping the original verdict and fix notes traceable. Finalize the document header as `PASS` at approval or closeout.

### 4. Fixing issues found during acceptance

Passing review does not mean the user accepts the change or that manual verification will be smooth. Finding problems during acceptance is normal. **Rule of thumb: never make the user juggle two worktrees.**

- **Fix in place in the active worktree by default**: whether it is a product bug, UX problem, missing scaffolding, or a broken dev script (like `dev.sh`), fix it right where acceptance is happening in its own atomic commit (e.g. `fix(dev): ...`). Only **completely unrelated new work** gets a separate worktree.
- **Scale re-review to actual impact — a new commit does not automatically void review**:
  - **Dev script / scaffolding / tooling fix** (does not change reviewed product behavior, interfaces, or contracts): separate commit, verify only the fix itself; **prior review remains valid, no re-review and no need to alter `reviewCommit`**.
  - **Bounded functional fix or small gap** (no design, key contract, or security boundary change): commit in the current worktree, rerun affected checks, explain the scope to the user; no automatic re-review if prior review still applies.
  - **Design, key contract, or security boundary change**: stop and ask the user whether to update the Proposal and arrange targeted re-review.
- Clear old `reviewResult` and `userAcceptance` in the same atomic Graph patch only when `reviewCommit`, `targetBranch`, the `planIds` set, or `worktree` path/branch/base actually changes, then restore what still applies after verification.
- **Decide trunk history at merge time**: a standalone `fix(dev)` commit can either squash in with the branch or be cherry-picked onto trunk separately at the user's choice — during acceptance, there is always just one worktree.

### 5. Integrate, verify, and close

- **Default order**: review passes → user accepts (tracked separately from technical verification) → user authorizes merge → **squash merge by default** onto the target trunk (`main`, etc., or the registered ontology space branch). Preserving history, editing trunk directly, reusing a worktree, or using a PR requires an explicit choice; do not push by default.
- **Verify what landed**: inspect the landed commit and content, then run the project's full local verification there. On failure, report that it landed but verification failed; do not archive, auto-revert, or merge again.
- **Merge before acceptance** (only if explicitly requested): review passes → merge → full trunk verification → user acceptance. Do not mark `done` beforehand; because a merge produces a normal commit, ordinary sync does not distinguish accepted vs unaccepted commits, so ask before syncing. On rejection, preserve state and follow the user's call; after acceptance, land only closeout docs (never re-merge code).
- **Closeout** (**only when the user explicitly confirms acceptance and closeout and all required checks pass**; review pass, merge consent, or a working app alone does not authorize closeout):
  - Record `delivery` (`merged` with real `landedCommit`; `pr` with `prUrl`; `no-change` with no manufactured commit).
  - Finalize docs: keep final headers (real verdict or authorized skip) and remove detailed review rounds. Mark Plans `done` and move to `done/`; move a Proposal to `implemented/` only when its entire authorized scope has landed. Verify any follow-up doc commit carries no unreviewed code.
  - While the worktree still exists, record `done` and verify the doc and Graph snapshot are committed. Then safely remove temporary files, the worktree, and the branch; finally remove the completed node and commit the updated Graph. If cleanup fails, keep the `done` node and evidence and retry only the failed step.
  - Abandon an unfinished node only on explicit user request: commit its last real state and abandonment basis before removal, then commit the Graph. Never infer rejection or bypass unmet prerequisites.

## Git checkpoints for delivery records

The coordinator commits each verified milestone locally without asking each time (a local commit saves progress; it does not authorize starting work, merging, pushing, installing, restarting, or releasing). Commit candidates before review handover. Proposals belong to their owning repo; Plans and `.wopal-space/flow-graph.json` belong to the space root. CLI/SDK read and write Graph data, not Git.

| Milestone | What to commit |
| --- | --- |
| Proposal / Plan approval | Approved document |
| Queue, start, rework | Approved source, Graph status, branch/worktree identity |
| Implementation, handover, review | Code/doc changes, `validating` + `reviewCommit`, review and fix evidence |
| Acceptance, landed verification | Actual outcomes, evidence, and versions (failures included) |
| Closeout or abandonment | Final docs and Graph; commit again after removing the node |

- **Keep evidence retrievable**: before editing/removing review details or clearing stale verdicts, confirm the original verdict, disposition, and any skip consent are already in Git; reviewers do not commit on the coordinator's behalf.
- **Keep commits clean**: do not commit on every tool call or create empty commits. The Graph is a single file — check `revision`, disk, diff, and staged content before committing, and check `HEAD` afterward. Coordinate concurrent edits or conflicts; never overwrite.
- **Multi-repo failure recovery**: repos commit separately. If one fails, preserve state, report what committed vs what did not, pause dependent steps, and reconcile Git/docs/Graph before repairing; never replay succeeded steps or overwrite from old snapshots.

## Git safety

1. **Check before writing**: confirm the target branch, workspace state, and no overlapping uncommitted edits. Stop and report if unsure — do not `stash`, `reset`, or overwrite.
2. **Prohibited commands**: `git reset --hard`, `git clean -fd`, `git checkout -- .`, unauthorized `git stash`, `git push --force`, and history rewriting (ontology sparse-checkout rules live in `ontology-evolution`'s `references/ontology-git.md`).
3. **Only stage owned files**: exclude unrelated cleanup, temp files, build output, and credentials (commit acceptance-blocking fixes separately as described above).
4. **Verify after acting**: exit code 0 is not enough — inspect the ref, `git status`, and file contents after commits, merges, or switches.
5. **Stop and ask the user**: merge conflicts, unexpected branch advances, discarding unmerged commits, deleting branches/worktrees, touching shared repos, or pushing. Never auto-pick a conflict side.

Before ontology Git work, read `ontology-evolution`'s `references/ontology-git.md` for sparse scope, assembly references, and cleanup. Verify squash merges by landed content rather than ancestry, and do not delete the source branch just because a merge succeeded.

## One-time migration check (legacy spaces only)

Apply only if a space still has `.wopal-space/plans/active-graph.json` (no migration script; commit ontology and space root separately):

1. Inspect the old Graph, Plans, worktrees, and evidence, and stop old writers sharing the ontology Git common dir;
2. Verify space-root `.gitignore` does not ignore `.wopal-space/flow-graph.json` and ignores only `flow-graph.json.*`;
3. If the old Graph is empty, `git rm` it; if it has active records, back it up under ignored `.wopal-space/backup/`, carry only verified progress into the new Graph, then untrack the old file;
4. If any step fails, keep state intact and never write new state through old tooling.
