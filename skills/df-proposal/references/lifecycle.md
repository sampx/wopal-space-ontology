# Proposal Lifecycle, Fields, and Migration

`SKILL.md` gives the state-machine outline; this file supplies the complete fields, migration checklists, and judgement rules for each step. Read it when you need the exact move.

## 1. Root and ownership

A Proposal belongs to **one** root:

| Owner | Root | Applies when |
|---|---|---|
| Product | `docs/products/{product}/proposals/` | The decision shapes product positioning, capability boundaries, or a convention shared across projects |
| Project | `projects/{project}/docs/proposals/` | The decision affects a single project or some of its modules |

Ontology is a single project at `.wopal/docs/proposals/`. A project Proposal designs, authorizes, and accepts changes in one project only. A product Proposal coordinates a multi-project goal; each project has its own approved child Proposal. Links to dependencies grant no write authority.

### Writing a cross-project link

Anchor the target at the **space root** and descend through the space's own directory names, so the link survives the checkout moving between a repository root and a worktree:

```text
# from projects/wopal-gateway/docs/proposals/implemented/feature/x.md
../../../../../../projects/ellamaka/docs/proposals/implemented/architecture/2026-11-27-y.md
#  ^ climb to the space root   ^ then descend through space-level names
```

After climbing out with `../`, the next literal segment must be a space-level directory — `projects/`, `docs/`, `.wopal/`, `labs/`, or `scripts/` — never a sibling repository name reached in one jump. `../../../../../ellamaka/...` and `../../../../../../ellamaka/...` are the same defect: they assume a particular nesting depth between the repository and the space, which a worktree checkout relocates. The space root itself is stable because it is the directory that holds `.wopal-space/`, and a worktree root is always a repository root.

A link that climbs into the space and then descends stays verifiable; a link that jumps straight to a sibling repository name does not. The checker enforces the anchored shape: a relative target that escapes this repository is rejected as `LINK_UNANCHORED_CROSS_PROJECT` unless it climbs exactly as many levels as separate the file from the space root and then descends through a real space-level name. The error states the expected depth, so the fix is mechanical. Prefer the anchored form even where a sibling path would happen to resolve.

Anchor cross-repository links from ontology records at the registered `.wopal` depth. The verifier recognizes an isolated ontology checkout by its matching Git common directory and uses the same depth, not the extra `.worktrees/<name>` segment. Old `docs/evolutions/` records live only in Git history and are not inputs to the new format.

## 2. Paths

```text
<proposals-root>/{lifecycle}/{class}/yyyy-mm-dd-<slug>.md
```

- `lifecycle ∈ {proposed, implemented, rejected, archived}`
- `class ∈ {feature, bug-fix, simplification, architecture, process, testing}` — feature: new capability; bug-fix: defect correction; simplification: removal or reduction; architecture: runtime structure and ownership; process: tooling, policy or workflow; testing: test infrastructure and strategy.
- The date is the **first-proposed** date. Migration and archiving never rename the file.
- The slug is lowercase kebab-case, 2–4 words, naming the decision rather than the document type.
- No status or version suffix (`-v2`, `-approved`, `-final`).

### Forbidden

| Forbidden | Why |
|---|---|
| Singular `proposal/` directory | Sitting next to `proposals/` creates two sources of truth |
| Unknown class directories (`refactor/`, `misc/`, `other/`) | Classification is enforced by a closed set; invented classes make search unreliable |
| Centralized `INDEX.md` | It duplicates the path metadata and makes every unrelated change contend over one file |
| `.i18n.yaml` bilingual triplets | This space does not pair languages; one decision, one language |
| `archived/implemented/` nesting | Only implemented records are archived; the level is implied |

## 3. Header

```markdown
# <Title>

Status: proposed

- **Class**: architecture
- **Created**: 2026-11-22
```

`Status` stands on its own line before the first body section, prefixed exactly `Status: `, and a file carries exactly one: two status lines mean two claims about the same record, which the verifier rejects. The verifier uses that line to cross-check lifecycle against directory. `Class` and `Created` are required on every formatted file — without `Class` the class-versus-directory check has nothing to compare, and `Created` is the date the topic was first proposed.

### Allowed values per directory

| Directory | Allowed `Status` |
|---|---|
| `proposed/` | `proposed`, `approved` |
| `implemented/` | `implemented` |
| `rejected/` | `rejected — <one-line reason>` |
| `archived/` | `implemented` (plus `Archived: YYYY-MM-DD`) |

An `archived/` record is **not** rewritten to `Status: archived`: archiving adds a date line only and freezes the body and status as they were.

### Approval fields

A file with `Status: approved` needs all three, and a missing one means it is not authorized:

```markdown
- **Approved**: 2026-11-22 — <approver>
- **Authorized scope**: <approved scope, including explicit exclusions>
- **Delivery**: direct
```

- `Approved`: the date and who made the call, written `YYYY-MM-DD — <approver>`. A date-looking word that is not a real calendar date, or a signature with no name, fails the check.
- `Authorized scope`: one sentence that answers what was approved and what was not. "Everything" with no boundary is not a scope.
- `Delivery`: `direct` or `plan` only, and it must be the user's choice.

The script can check that all three exist and are well-formed, but **a passing check does not mean anyone approved**. Approval is the user's decision; recording it is the agent's job. Once the user makes the call the agent writes these three lines, and the agent never makes the approval decision for the user.

### Review verdict line

```markdown
- **Review**: PASS — 2026-12-10
```

Omit the verdict before review. Record one verdict line once reviewed. The current target must pass independent review before approval. The line records only the verdict; findings and evidence live in the `## Review` section at the end, and a verdict here that disagrees with that section is a contradiction the validator reports.

This line is the Proposal's own history, so it **survives approval**. What approval removes is the detailed `## Review` section, because those findings do not help implementation and only consume the implementer's context. A new Proposal starts without this line.

### Delivery verification verdict line (optional)

```markdown
- **Verification**: PASS — 2026-12-20
```

Record one line after implementation completes and the user verifies, paired with `## Review and Verification` at the end. Omit it for partial delivery or pending acceptance.

### Archive fields

```markdown
Status: implemented
Archived: 2026-11-22
```

`Archived` sits immediately below `Status: implemented` — the next line, not merely somewhere in the header — fixed at `YYYY-MM-DD`. It is the only content archiving may write.

## 4. Body skeleton

### `proposed/` (including `approved`) — target state

Fixed entry and exit sections; `Design Decisions` is optional:

```markdown
## Problem
## Design Basis
## Proposal
…(0..N bespoke design sections)…
## Design Decisions
## Acceptance criteria
```

- `## Problem`: why this has to happen now. It must stand without the solution — a reader understands the pain before reading the proposal.
- `## Design Basis`: applicable design authorities, inherited constraints, and explicitly changed existing design.
- `## Proposal`: determinate and complete target design per `specification.md`; organize bespoke sections by domain.
- `## Design Decisions` (optional): rationale only. Record a choice here only when changing it would be costly, a future reader would find it puzzling without context, and real alternatives were weighed; state context, choice and reason in one to three sentences. Never restate behavior already stated in `## Proposal` — the target solution owns it. Put risk controls in target contracts.
- `## Acceptance criteria`: cover important contracts; a third party can judge met or unmet.

### Temporary review records

The current target must pass independent design review before approval. The reviewer writes their own record in the designated business Proposal. The implementer does not self-review, and the controller does not transcribe the result. Place the record at the end, before `## References` if present. Keep one section for the current stage, starting with `- **Verdict**: PASS`, `REVISE`, or `BLOCK`, followed by findings and evidence. Store no reviewer name, date, or round history. Absence means no result is recorded for the current stage. A review record does not change `Status` or substitute for approval or acceptance. Mirror the design-review verdict into the header `Review` line; implementation review updates only its own section and preserves the approved design-review verdict. Use repository-relative evidence locations and run this skill’s Proposal validation after writing the record; the verifier rejects a section that belongs to a stage the file has already left.

- `Status: proposed`: The proposal reviewer writes `## Review`. The verdict applies only to the design reviewed. After a material revision, do not rely on the prior verdict as evidence of a current pass; whether to re-review is the user's call, and after re-review the reviewer replaces both the record and the header verdict line.
- `Status: approved`: The reviewer appointed by the user writes `## Review and Verification`. Record the delivery version checked, checks actually performed and their results, findings, and unverified items. After rework, do not rely on the prior verdict for a changed candidate; the reviewer replaces the record after re-review.

Approval removes the detailed `## Review` section but keeps the header `Review` verdict line. If the user wants another review after approval, return the status to `proposed` (see the return step in the migration checklist) instead of attaching `## Review` to an `approved` file.

The reviewer writes the record on every formal review round without separate authorization. The controller identifies the writable canonical Proposal and reviewed version; if evidence is checked in a fixed snapshot, identify the corresponding canonical record separately. Before writing, confirm stage, version and concurrent changes. If actual write access is unavailable, the target no longer matches or a conflict exists, return the report and explicitly identify the incomplete record. The controller resolves the impediment; the reviewer completes the write personally. Do not bypass access controls or have the controller transcribe it.

### `implemented/` — present tense

Fixed entry and exit sections; `Design Decisions` is optional:

```markdown
## Problem
## Design Basis
## Decision
…(0..N bespoke sections)…
## Design Decisions
## Consequences
```

Forbidden headings (their presence is a format error):

- `## Proposal`
- `## Plan`
- `## Migration plan`
- `## Acceptance criteria`

An implemented record describes delivered decisions. Retain the design basis and important decision rationale. `## Consequences` records only the material residual risks and costs that still constrain future work; it is not an acceptance log, does not copy test or gate results, and does not restate what was delivered.

### `## References` (optional, all lifecycles)

Record only reference sources outside this project, with a short note on what each contributed:

- External protocol specifications, standards, and vendor public API documentation.
- External open-source projects or materials researched and drawn from.
- Design or reference materials in other repositories within the workspace.

Do not put either of these here:

- This project's own DESIGN documents or Proposals — they belong in `## Design Basis` (or inline where relevant); never repeat them at the end.
- This project's own source code, test files, symbols, commits, Issues, Plans, or file inventories — those paths churn with refactors and would force edits to a frozen historical record.

Omit the section entirely when none of the three categories apply.

### `rejected/`

Keep the proposal-time structure (a `## Acceptance criteria` or `## Plan` is fine); the verdict is on the status line. When the rejection is retained for its guardrail value, the body should explain why the idea was tempting and why it ultimately fails.

### `archived/`

Keep the body and sections as they stood at archiving, plus the `Archived` line. Once frozen it need not satisfy any active skeleton rule, and its outbound links are not checked.

## 5. Migration checklists

### `proposed` → `approved`

1. Confirm the user explicitly agreed, and what scope they agreed to.
2. Confirm that the text being approved is the version the current `## Review` covers. A material revision after that review needs a fresh review first and must pass it.
3. Add `Approved`, `Authorized scope`, `Delivery`.
4. Set `Status` to `approved` and remove the detailed `## Review` section in the same change; keep the header `Review` verdict line.
5. **Keep the location**: it stays in `proposed/<class>/`.
6. **Commit the approved Proposal before creating the delivery branch or worktree.** Commit it on the integration branch so it becomes part of the delivery baseline.

### `approved` → `proposed` (the user asks for another review)

The user may ask for another review after approving, whether or not the text changed. Then:

1. Set `Status` back to `proposed`.
2. Remove `Approved`, `Authorized scope`, and `Delivery`.
3. Keep the header `Review` verdict line as-is until the new review replaces it.
4. Keep the location.

While it is back at `proposed` the Proposal no longer authorizes implementation. After the new review passes, the user approves again through the `proposed` → `approved` checklist above. This is an ordinary round trip, not an error state.

Staying in `proposed/` is deliberate: during delivery, Plans and sibling proposals point at the original path, and moving it breaks them. Present-state `DESIGN.md` / `DESIGN-<module>.md` (including `## References`) must never back-link to a proposal while it sits in `proposed/` or `rejected/`; DESIGN documents link only after it moves into `implemented/` (or sealed `archived/`).

### Maintain an `approved` Proposal before acceptance

Follow the pre-acceptance maintenance rules in SKILL.md. Integrate explicit user-authorized changes into the current Proposal preferably before code changes: scope, design basis, target design, acceptance criteria, and affected decision rationale and residual risks. Retain its path, status and baseline. Replace superseded statements rather than append a process log. Automated implementation cannot change authorization autonomously.

### `approved` → `implemented`

Preconditions: the approved scope is **fully** delivered and the user has accepted it.

1. Move to `implemented/<class>/` without renaming.
2. Set `Status` to `implemented`.
3. In the same change, rewrite the skeleton: `## Proposal` to `## Decision`; put the material residual risks and costs in `## Consequences`, remove planning-era headings, and retain the design basis and important decisions. Once final verification and acceptance pass, remove `## Review and Verification` in this transition; keep it for partial delivery or pending acceptance.
4. Convert the prose to the present tense; remove "planned", "pending", "v1 for now".
5. Sync the affected present-state DESIGN (`DESIGN.md` / `DESIGN-<module>.md`) in the same delivery and add the relative link inline at the sentence whose behavior the record justifies. DESIGN carries no decision-log section.
6. Repair every inbound link pointing at the old path.

Partial delivery does not migrate: it stays in `proposed/` with `Status: approved`, and delivery evidence states which part is done.

### Review final closeout before landing

After complete approved scope, independent implementation review and user acceptance, migrate the new Proposal as a separate record by default. Absorb it into an active implemented record only with explicit user confirmation of the target and retained content. Keep frozen history untouched. Commit closeout on the isolated source branch, or on the registered branch for non-isolated delivery. Before formal integration or finalizing closeout the controller checks:

1. The actual diff from `reviewCommit` to the closeout commit contains only authorized and accepted document finalization: Proposal migration or authorized consolidation, present-state DESIGN, GLOSSARY and related links. It adds no code, behavior, or design beyond the accepted target.
2. When consolidating, effective decisions, rationale, residual risks and costs all survive without conflicting claims; the commit message or existing delivery evidence names the absorbed Proposal, approval and acceptance evidence, and Git versions.
3. `verify-proposals.py` with the affected inbound-link scopes, `verify-docset.py`, and applicable rules gates pass. Pure documentation closeout needs no repeat implementation review. A substantive code, behavior or approved-design change blocks landing and returns to implementation, independent review and acceptance.

### `proposed` / `approved` → `rejected`

When the user explicitly abandons the entire undelivered Proposal, move it to `rejected/<class>/`, preserve its identity, record `Status: rejected — <one-line reason>`, and repair inbound links. Removing one Flow Node does not reject the entire Proposal. Preserve delivered decisions and verification evidence; do not automatically revert work or remove process artifacts.

Treat deletion of the record or process artifacts as a separate authorization and check preservation and inbound links. Deletion is not an alternative to the rejection transition.

### `implemented` → `archived`

Preconditions: the mission is complete and the record no longer guides daily work.

1. Move to `archived/<class>/` (no `implemented` level).
2. Insert `Archived: YYYY-MM-DD` below `Status: implemented`.
3. Change **nothing else**: no translation, no reordering, no fact updates, no link repair out of the record.
4. Repair or delete inbound links from active documents. Active prose may intentionally cite the archive as history, but the archive is not present-state authority.

Small UI adjustments and purely mechanical changes are **not** archived; delete them and repair inbound links. Archiving is not a trash can.

### `implemented` → delete

Only when the whole decision has been fully absorbed by a new proposal, with every unique rationale, alternative, cost, verification method, and known gap carried over and every inbound link repaired. Check item by item; never rely on Git history as the only copy.

## 6. Inbound link maintenance

Scan for inbound links on every move, rename, and delete:

```bash
rg -n "<old filename or path fragment>" <docs-root>

# then let the verifier check the referring files as well
python3 scripts/verify-proposals.py <proposals-root> --link-scope <docs-root>
```

Handle three cases:

1. Links into present-state documents — retarget to the new path;
2. Links citing history — retarget into `archived/`, or drop;
3. Proposal-to-proposal links — repair in the same change.

The verifier checks relative outbound links in non-frozen directories and local inbound links inside the same tree. `--link-scope <docs-dir>` extends the scan to the documents that cite proposals — pass it once per directory (repeatable) so a move or deletion is caught at the caller instead of waiting for a human to notice. Archived records are excluded from link checking in both directions. When checking the ontology, links to registered `.wopal` from Proposal bodies and external documents resolve against the same checked snapshot; a missing target in that snapshot is an error. Other cross-repository links still need a space-root anchor. Correctly anchored targets not visible in the current layout are warnings for manual verification. Relative links outside Git still use strict checking.

## 7. Verifier boundaries

`scripts/verify-proposals.py` performs **single-snapshot static determinism checks** only:

- Directory tree, six-class closed set, path naming with a real calendar date, no `proposal/` and no `INDEX.md`;
- A parent-directory entry point also rejects a competing singular `proposal/` beside `proposals/`;
- `{lifecycle}` matches the header `Status`, and the header carries exactly one status line;
- The identity fields every formatted file needs (`Class`, `Created`) and their values;
- Required and forbidden skeleton headings;
- Temporary review records as stage markers: `## Review` only while the proposal is unapproved, `## Review and Verification` only while it is approved, neither in `implemented/`, and either one starting with a `- **Verdict**: PASS | REVISE | BLOCK` line. `rejected/` and `archived/` are not checked;
- The three authorization fields, a real `Approved` date with a named approver, and the `Delivery` value for `Status: approved`;
- `archived/` requires `Status: implemented` with `Archived: YYYY-MM-DD` on the line directly below it, and its outbound links are not checked;
- Non-frozen relative outbound links resolve, no local absolute paths (a segment inside an HTTP(S) URL is not a local path), local inbound links are not broken. A target that escapes the referring file's Git repository and is absent from the current layout becomes a `LINK_OUTSIDE_REPOSITORY` warning; warnings are printed and counted but never change the verdict.

It does **not** do: a history database, a frozen-content hash manifest, Git history rollback comparison, or cross-repository full scans. Cross-commit state rewind (for example moving a former `implemented/` file back to `proposed/`) and archived-body tampering are guarded by the agent rules and normal review.

Filename slug length and section order are writing conventions, not structural invariants: the script checks presence, not shape.

Every Markdown record must be in the current lifecycle/class layout with required metadata. A root-level Markdown file, misplaced record or missing metadata fails verification.
