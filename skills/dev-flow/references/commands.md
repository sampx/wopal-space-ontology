# Command and Operation Reference

Use read-only queries, CLI delivery records, the skill's Plan validator, and native Git and `gh`. Confirm exact arguments with the installed version's actual `--help`.

## CLI entry points

| Purpose | Entry |
|---|---|
| Flow Graph delivery node | `wopal space df status\|create\|update\|remove` |
| Issue read-only query | `wopal space issue list\|view` |
| Plan read-only query | `wopal space plan list\|view` |
| Proposal read-only query | `wopal space proposal list\|view` |
| Formal delivery check | `python3 .wopal/skills/dev-flow/scripts/verify-flow.py <target> [--project <id>] [--authorized-direct] [--deferred] [--requires <nodeId>]...` |
| Mechanical Plan validation | `python3 .wopal/skills/dev-flow/scripts/verify-plan.py <Plan path> [--project <id>] [--require-review-fields]` |
| Issue writes | Agent calls native `gh` (explicit `--repo`) per `references/issue-guide.md` |
| Git and worktrees | Native Git and `git-worktrees` (ordinary projects); `ontology-evolution` guidance and `ontology-worktree.sh` (ontology) |

The CLI does not orchestrate steps, run Git, or write Issues/Plans/Proposals. Confirm arguments with `--help`; do not restore retired command entries.

## Flow Graph operations

```bash
wopal space df status --json
wopal space df status --project projects/app --status implementing --json

wopal space df create --input-json - --confirm --json <<'JSON'
{"id":"<uuid>","projectId":"projects/app","title":"<title>","workflowMode":"direct",
 "source":{"kind":"proposal","locator":"proposal:projects/app:2026-12-16-demo"},"planIds":[],"expectedRevision":null}
JSON

wopal space df update --input-json - --confirm --json <<'JSON'
{"expectedRevision":"<rev>","changes":[{"op":"node.patch","id":"<uuid>","patch":{
 "targetBranch":"main","worktree":{"relativePath":".worktrees/<slug>","branch":"<branch>","baseCommit":"<40-sha>"},
 "status":"implementing"}}]}
JSON

wopal space df remove <id> --revision <rev> --reason completed --confirm --json
```

- Graph writes are not Git commits; the coordinator follows the [Git checkpoints](delivery.md#git-checkpoints-for-delivery-records), verifying the full node record is committed before removal.
- `--confirm` is an explicit write request, not a substitute for user approval. Failures return stable error codes (such as `DF_REVISION_CONFLICT`, `DF_TRANSITION_INVALID`, `DF_DEPENDENCY_UNSATISFIED`); reread `status` and reconcile facts first.
- Check authorization and evidence before updating the node. Record `done` only after the user explicitly confirms acceptance and authorizes closeout.
- Status is only `pending → implementing → validating → done`; `validating` may return to `implementing` after clearing old `reviewResult` / `userAcceptance`.
- Delivery scope or work-identity changes (`reviewCommit`, `targetBranch`, `planIds` additions/removals, `worktree` branch/baseCommit/relativePath) must clear old review and acceptance conclusions in the same patch; order-only changes do not invalidate. Standalone dev-script/tooling fixes committed in the same worktree during acceptance that do not change reviewed product behavior or contracts do not require altering `reviewCommit` or clearing the passed review.
- A node's `source`, `projectId`, and `workflowMode` are immutable after creation; removed node IDs are never reused.
- Recording contract, recovery, and acceptance steps live in `references/delivery.md`.

## Query operations

```bash
wopal space issue list --project projects/app --state open --json
wopal space issue view 42 --repository github.com/owner/repo --json
wopal space plan list --project projects/app --source proposal:projects/app:2026-12-16-demo --json
wopal space plan view my-plan --project projects/app --json
wopal space proposal list --project .wopal --lifecycle proposed --json
wopal space proposal view 2026-12-16-demo --project .wopal --json
```

Example arguments are illustrative; actual projects, planName, proposalName, and states depend on the current Space. Query results list only non-`done` nodes in `activeDeliveries`, and report a missing or corrupted Graph separately through `graphStatus`.

## Formal delivery check

Run from the space root. The target is a Proposal/Plan path (space-relative or absolute), canonical Issue locator or delivery-node UUID. Use a UUID when multiple deliveries cannot be uniquely resolved.

- `--project` is only for an Issue locator; specify it when the Issue has multiple registered project associations. Supply `--authorized-direct` only for an explicitly authorized Issue Direct; it is not proof of authorization.
- `--deferred` identifies an explicitly deferred or abandoned unregistered delivery; reconcile an existing node instead of automatically removing it. Repeat `--requires <nodeId>` only for agreed prerequisites still in Graph.
- The first line is `<target> | <state> | <result>`: `OK` and `WAIT` exit 0, `INCOMPLETE` exits 1, `UNKNOWN` exits 2. OK means no observable omission in the checked records; WAIT is normal waiting. Correct definite omissions and recheck, or establish unknown facts first. The check never writes or executes suggestions.

## Plan document validation

```bash
python3 .wopal/skills/dev-flow/scripts/verify-plan.py .wopal-space/plans/app/my-plan.md --require-review-fields
```

Read-only validation of `wopal-plan/v1` format, header metadata uniqueness, `Project ID` and `Source` validity, Task ID uniqueness, and Done checkbox syntax; it also rejects template/HTML-comment residue. `--require-review-fields` checks that a new Plan's `Status` and `Verification` are present, unique, valid, and consistent with retained details, and validates optional `Review` when present (rejecting `Review: PENDING`/`SKIPPED` on new documents); old documents remain compatible under default scans without backfilling. A passing script does not prove approval or authorization. CLI queries do not replace this check. It does not judge design basis or Task quality — plan quality review uses `df-proposal-review` in Plan mode. Agents edit Plan and Proposal documents directly; the CLI has no write operations for them.

Proposal review-field validation uses `verify-proposals.py <root> --require-review-fields <proposal path resolved from cwd>` as listed in `df-proposal/SKILL.md`.

## Issue writes (native gh)

Operate on the target project repository with explicit `--repo`; resolve repository identity first per `references/issue-guide.md`:

```bash
gh issue create --repo owner/repo --title "add skills remove command" --body-file - --label "type/feature"
gh issue edit 42 --repo owner/repo --add-label "type/bug"
gh issue close 42 --repo owner/repo --reason completed
gh issue delete 42 --repo owner/repo   # only for mistaken Issues with explicit user authorization
```

Prefer `wopal space issue list/view` for queries; never fall back to the space-root repository.

## Git and worktrees

- Common Git discipline, prohibitions, and stop conditions live in `references/delivery.md` and are not repeated here.
- Ordinary projects: isolated worktree by default, using `git-worktrees` and native Git; squash is default, while preserved history, PR, direct trunk edits, or reusing an existing worktree require an explicit user choice.
- Ontology: read `ontology-evolution`'s `references/ontology-git.md` first, create isolated worktrees with `ontology-worktree.sh`, and use native Git for other writes.
