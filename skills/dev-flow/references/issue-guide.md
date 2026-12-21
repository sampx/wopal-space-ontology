# Issue Authoring Guide

An Issue records a problem or task inside settled design. An Issue belongs to the target ordinary project's own GitHub repository, not a centralized space-root repository, and is not routed by `project/*` labels. The ontology uses no Issues; follow `ontology-evolution` to distinguish direct work within settled design from design changes requiring an approved Proposal.

An Issue cannot authorize a design change. When a new, adjusted, or overturned design decision is needed, return to `df-proposal`. After explicit user authorization, work inside settled design may go Direct; a Plan is created only when the user explicitly chooses Plan. Issue management does not start a Plan.

## Project ownership and repository identity

1. Resolve the registered project, actual Git remote, and full repository identity (`host/owner/repo`) first. Ordinary project identity uses the space-registered project ID (such as `projects/app`).
2. When multiple remotes are ambiguous, the repository is not GitHub, or permission is insufficient, report the actual resolution result and failure cause and stop writing. **Never fall back to the space-root repository and never guess the repository.**
3. Same-number Issues across projects never collide: every lookup and record uses the full `host/owner/repo` + number; only the pair is a unique identity. Plan `Source` and Flow Graph `source.locator` both write `issue:<host>/<owner>/<repo>#<number>`; links point only to the real Issue and never copy its authoritative state.
4. Legacy Issues in the space-root repository keep their original identity and traceability links. Do not automatically transfer, renumber, delete, or close them; migration requires separate explicit authorization and must verify actual GitHub results.

## Queries

Use read-only CLI commands (verify against the installed version's actual `--help`):

```bash
wopal space issue list --project projects/app --state open
wopal space issue list --repository github.com/owner/repo --state all --json
wopal space issue view 42 --project projects/app --json
wopal space issue view 42 --repository github.com/owner/repo
```

- `--project` filters by registered project and `--repository` by full repository identity; when both are given they must agree.
- Results distinguish repository identity from project associations; same numbers across repositories are not merged. `activeDeliveries` shows only linked delivery nodes not in `done`; when the Graph is missing or corrupted, documents/Issues remain readable and association status is reported separately.
- When CLI coverage is insufficient, read-only native `gh` with explicit `--repo` is acceptable, but it never replaces repository identity resolution; never query the space-root repository directly.

## Create, edit, close, merge cleanup, and delete

Creation, editing, closing, merge cleanup, and authorized deletion are performed by the Agent through native `gh` (explicit `--repo`) per this guide; no duplicate CLI/SDK write operations are built. See your actual `gh` version for exact syntax:

```bash
gh issue create --repo owner/repo --title "add skills remove command" --body-file - --label "type/feature"
gh issue edit 42 --repo owner/repo --add-label "type/bug"
gh issue comment 42 --repo owner/repo --body-file -
gh issue close 42 --repo owner/repo --reason completed
```

- Before writing, confirm `--repo` is the target repository resolved in step 1 and state which Issue identity will be changed.
- Labels carry only that repository's own semantics; do not route or migrate by relying on `project/*` labels.
- **Merge cleanup**: when several Issues describe the same implementation, use native `gh` to record merged sources (links/numbers) in the retained Issue, write `Merged into: #N` in each merged Issue, remove active labels, and close it as `not planned`. Repeating the cleanup is idempotent; Issues already merged elsewhere are not rewritten again.
- **Delete**: only for Issues created by mistake. Deletion requires explicit user authorization; use `gh issue delete` or equivalent native capability and verify the actual GitHub result. Do not substitute close for deleting junk records.
- Creation, editing, closing, merge cleanup, and deletion all follow existing title, type, content, and management conventions (below); no second format is introduced.

## Title and type

An Issue title is free text, optionally carrying a loose type prefix:

```text
<free description>
<type>: <description>
<type>(<scope>): <description>
```

- If a `type` is present it must be valid; `scope` is optional; `description` is an English imperative phrase, ≤ 70 chars after the type prefix, and the full line ≤ 100 chars.
- Titles use English; body content uses the user's preferred language.
- Type label semantics follow the target repository's conventions:

| type | Use |
|---|---|
| `feature` | New feature |
| `fix` | Bug fix |
| `perf` | Performance improvement |
| `refactor` | Refactor |
| `docs` | Documentation |
| `test` | Tests |
| `chore` | Tooling / build |
| `enhance` | Feature enhancement |

Examples: `add skills remove command`, `fix: handle expired tokens`, `perf(sync): reduce issue body rewrite cost`.

## Five-section Issue body

All Issue bodies use these five sections in order:

| Section | Heading | Purpose |
|---|---|---|
| 1 | `## Goal` | One-sentence goal |
| 2 | `## Context` | Background, research findings, decision basis, references |
| 3 | `## Scope` | `### In` + `### Out`, explicit boundaries |
| 4 | `## Acceptance Criteria` | Verifiable completion conditions; refined into Tasks when using a Plan |
| 5 | `## Related Resources` | Table of related documents (Plan, Proposal, PRD, etc.) |

Roadmap-generated Issues may keep `- **Product**` / `- **Phase**` metadata lines before `## Goal`; Slice Issues may keep `## Depends on` and `## Demo`. Preserve such existing content when editing or syncing; do not rewrite or normalize unrelated sections.

## Relationship with Plans and Proposals

| Scenario | Flow |
|---|---|
| Issue inside settled design, user explicitly chooses Plan | Create a same-project Plan with `Source` `issue:<host>/<owner>/<repo>#<number>` and `planIds` linking that Plan |
| Issue inside settled design, user explicitly authorizes Direct | Direct implementation; Flow Node `source.kind` is `"issue"` with the same locator; no Plan is created |
| Issue requires a design change | Return to `df-proposal`; after approval follow the Proposal's `Delivery` into Direct or Plan |
| Several Issues are actually one implementation | Merge cleanup first, then one Plan or one Direct implementation |

Register an explicitly authorized Issue Direct by default, without creating a Proposal or Plan; wait if the user explicitly defers. Apply the [dev-flow formal delivery check](../SKILL.md#formal-delivery-check) to authorization, registration, handoff and closeout. Issue Direct requires the same independent implementation review, acceptance and landed verification as other formal deliveries; record the report and disposition evidence in Graph under the delivery guide.

When one delivery node links multiple Plans, those Plans must belong to the same project, carry the same canonical `Source` (matching the node `source`), and share workspace, review, user acceptance, and formal delivery. Plans from different Issues or Proposals get separate nodes, never mixed in one node. The Plan document itself holds Task definitions and `- [ ] Done` / `- [x] Done` progress; the Issue does not copy Task progress, and a Plan does not own node status.

## Post-delivery updates and failure handling

- After actual delivery reaches the user-confirmed result, update or close the Issue with native `gh` per user authorization and existing conventions; verify the repository and Issue identity before writing.
- For partial delivery, failure, or remaining scope, do not mistakenly close the Issue; state the delivered part and remaining scope truthfully when updating.
- Only after the whole Proposal is fully delivered and user-accepted does `df-proposal` migrate it to `implemented/`; completing a single Plan or Task does not auto-close other sources or the whole Proposal.
- When Issue maintenance fails (permission, network, ambiguity, rate limit, etc.), report actual Git and Flow Graph state plus the failure; retrying an Issue operation does not repeat Git integration or rewrite completion facts already recorded in the Graph.
