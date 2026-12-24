# Troubleshooting and Recovering

Use this guide when a query, Flow Graph write, Plan validation, Git step, or Issue update fails or looks inconsistent. First preserve real evidence and stop affected work; never fabricate success, replay a landed merge, or hand-edit Graph state.

## Flow Graph operations

| Failure | Handling |
|---|---|
| `DF_CONFIRM_REQUIRED` | Add the explicit `--confirm` write request to the CLI call; say clearly which write is intended. `--confirm` is not user approval. |
| `DF_REVISION_CONFLICT` | Reread `wopal space df status --json`, reconcile actual Git/document state, then retry only the not-yet-applied change with the latest `revision`. Never blind-resend. |
| `DF_TRANSITION_INVALID` | Check the four-state contract (`pending → implementing → validating → done`, `validating` may return to `implementing` with old `reviewResult`/`userAcceptance` cleared together) and required fields (for example `targetBranch`, complete `worktree`, `planIds` in Plan mode, `delivery` before `done`). |
| `DF_DEPENDENCY_UNSATISFIED` | All incoming-edge prerequisite nodes must be `done` before `implementing`; removing an unfinished node with outgoing edges is refused. Decide edges or downstream disposition with the user first — never delete a node to auto-release dependents. |
| `DF_REFERENCE_INVALID` | Fix the `projectId`, canonical `source.locator`, or workspace path to the real registered identity; never rewrite `source` to splice authorities. |
| `DF_WORKTREE_CONFLICT` | Two unfinished nodes point to the same real directory or nested paths, or claim the same branch in one project. Resolve real workspace ownership before continuing. |
| `DF_NODE_CONFLICT` | A node with the same ID exists with a different immutable identity (`projectId`, `workflowMode`, `source`); use the original node or a new non-reused ID. |
| `DF_LOCK_BUSY` | Graph file lock is held; wait and retry after rereading. Do not seize or hand-edit locks or failure residue. |
| `DF_GRAPH_INVALID` / `DF_WRITE_FAILED` | The Graph file is corrupted/unsupported or writing failed. Preserve the file bytes and failure residue, inspect actual Git/documents first, and report rather than rebuilding blindly. |
| `DF_NODE_NOT_FOUND` | A repeated remove found nothing; do not infer past completion. Reread `status` and reconcile real delivery evidence. |
| Write succeeded but response lost | Reread `status` and reconcile facts; remember `create` with an identical immutable identity returns the existing node (`alreadyExists: true`) without overwriting. |

When Git succeeded but a Graph write failed, reconcile actual commits, documents, and evidence first, then repair the record. Do not replay the merge. When the Graph is missing, `revision: null` only means there is no snapshot; an update with a known old `revision` cannot treat it as fresh initialization.

## Plan validation and query

| Failure | Handling |
|---|---|
| `PLAN_FORMAT_INVALID` | Fix the `wopal-plan/v1` header/task syntax: single `Format`/`Project ID`/`Source`/`Design Source`, `Project ID` matching directory-derived project (`.wopal` for ontology), legal `Source` (Issue forbidden for ontology), unique Task IDs, one `- [ ] Done`/`- [x] Done` per Task. |
| `PLAN_LEGACY_FORMAT_UNSUPPORTED` | The Plan lacks `- **Format**: wopal-plan/v1`; it is old format and skipped by lists. Preserve history; do not migrate in bulk. New Plans must use the v1 format. |
| `PLAN_FORMAT_UNSUPPORTED` | Unknown `Format` value; replace with `wopal-plan/v1` after confirming the document is meant to be a current Plan. |
| `PLAN_SCOPE_INVALID` / `PLAN_NOT_FOUND` / `PLAN_AMBIGUOUS` | Confirm the Plan lives under `.wopal-space/plans/<project>/` (or its `done/`) with a legal planName; use `wopal space plan list` to locate and `wopal space plan view <planName> --project <id>` to inspect. Duplicate identities are reported as ambiguity, not silently chosen. |
| `PLAN_DOCUMENT_INVALID` (validator) | Remove author-only template residue: HTML comments and template placeholders left in the finished Plan; or fix the reported `Status` (`proposed / approved / done`), missing/duplicate/invalid `Verification` or optional `Review` values/dates (omit `Review` when unreviewed; no `PENDING`/`SKIPPED` under `--require-review-fields`), an ambiguous or repeated `- **Verdict**:` line, a `BLOCK` / `REVISE` conclusion left on a `done` Plan, and header-detail consistency. `--require-review-fields` requires `Status` and `Verification` on new documents while keeping `Review` optional; legacy documents remain compatible under default scans. |
| `REVIEW_FIELD_*` (proposal validator) | Fix the proposal header `Verification` / optional `Review`: `REVIEW_FIELD_MISSING` when `Verification` is missing under `--require-review-fields <proposal path>` (including a rejected file named explicitly), `_DUPLICATE` for repeats, `_INVALID` for bad values/dates (or `Review: PENDING`/`SKIPPED` under `--require-review-fields`), `_MISMATCH` when header and detail disagree, when `## Review` lacks a header verdict under `--require-review-fields`, when an `implemented/` proposal still carries `BLOCK` / `REVISE`, or when an unresolved `BLOCK`/`REVISE` verdict on a `proposed`/`approved` proposal lacks its detail. For a staged delivery, put `- **Scope**: partial — <covered range>` on the line directly after Verdict in the partial detail and keep whole-proposal `Verification` as `PENDING`. |
| Query returns `graphStatus: "corrupted"` or `failures[]` | Documents/Issues remain readable; association failed separately. Report `graphError`/failures, inspect real Graph state, and fix the cause before relying on `activeDeliveries`. |

## Git, worktrees, and recovery

| Situation | Handling |
|---|---|
| Merge conflict | Stop and report both sides and the retention choice; the user decides. Never pick `--ours`/`--theirs` automatically. |
| Unexpected commits or branch movement | Inspect actual refs/status and report; do not reset or overwrite others' work. |
| Need to discard unmerged commits, delete a branch/worktree, touch shared repository, or push | Stop and obtain explicit user authorization first. |
| Dirty workspace with unrelated changes | Do not stash/reset/clean. Only touch files owned by this task (acceptance-blocking fixes stay in the current worktree) and stop if overlapping files belong to someone else. |
| Worktree cleanup blocked | Cleanup stops when tracked changes, non-ignored untracked files, or local-only submodule work may be the only copy. Save or publish the reported local work, then retry. Ignored caches/build output do not block cleanup. |
| Squash delivery verification | Verify landed content, authorized delta, and evidence; squash does not rely on commit ancestry. A successful merge does not authorize deleting the source branch. |
| Merge-before-accept | The merge is an ordinary Git commit. Ordinary sync does not distinguish accepted vs unaccepted commits — ask the user before syncing. |

## Issue maintenance failures

- Permission, network, rate-limit, ambiguity, or non-GitHub repository errors: report the resolved repository identity, actual Git and Graph state, and the error; stop writing to that repository. Never fall back to the space-root repository.
- Retrying an Issue operation after a successful Git integration and Graph update must not repeat integration or rewrite recorded delivery facts.
- Partial delivery, failure, or remaining scope: do not close the Issue; update truthfully when authorized.
