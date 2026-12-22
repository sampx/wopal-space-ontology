---
name: df-proposal
description: >
  Discuss, write, revise, or maintain product and project Proposals, including settling design contracts and acceptance, recording approval, migration, archival, and supersession.
---

# df-proposal — Business Proposals

A Proposal is the **target design specification** for a change: concrete contracts, material decisions, and acceptance criteria. The agent proactively investigates, analyzes, initiates design discussion, and records confirmed specifications incrementally; the user decides material design tradeoffs.

## Responsibility and authority

| Object | Responsibility |
|---|---|
| PRD / product DESIGN | Product intent, governing architecture, and capability boundaries |
| Project/module DESIGN | Verified delivered behavior, responsibilities, and contracts |
| GLOSSARY | Canonical domain terminology and definitions |
| Proposal | Target solution for a proposed change; authority for the change once approved |
| Issue / Plan / Task | Work within settled decisions or delivery organization, progress, and evidence |

DESIGN is the formal design document. A proposal establishes a design or changes one. During proposal work, read applicable DESIGNs and GLOSSARY, analyze constraints, and settle the target solution. **Record undelivered target contracts and changed terminology in the Proposal only.** Do not pre-write project/module present-state DESIGN or link back from it to unimplemented or rejected Proposals. After verified implementation, `df-implement` synchronizes present-state documents under `dev-doc-master`.

An approved Proposal owns the target only for the authorized change; unchanged architecture, contracts, and engineering rules remain binding. Settle design contracts and leave internal implementation free. Public APIs, inter-module interfaces, data models and behavior rules are design, not coding choices delegated to implementers.

## When a Proposal is required

Before implementation, check applicable present-state DESIGN, settled decisions, actual authorization, and real code. The sole design test is whether the target can fully follow those decisions. The entry point, change size, file count, and labels like “optimization” or “fix” do not change the result.

- Ordinary projects and the ontology implement and verify within settled behavior, responsibilities, interfaces, and constraints under explicit authorization; synchronize fact drift in place. A fix, optimization, or capability asset edit alone does not require a Proposal. Create a Proposal only to add, change, or overturn a design decision: record the target design and acceptance, follow the user-confirmed review arrangement, obtain approval, implement, then synchronize present-state DESIGN after delivery.
- Ontology work also follows `ontology-evolution` guidance and does not use Issues. Synchronization and assembly retain their own authorization.
- If settled decisions cannot be shown to cover the target, investigate and settle the design before starting. If implementation exposes a necessary adjustment to an approved but unaccepted target, stop affected work, obtain explicit user authorization, update the current Proposal, and recheck affected evidence.

## Workflow overview

Enter at the stage the user requests; simple approval, migration, or fact maintenance need not repeat solution discussion.

| Stage | Core work | Output or completion |
|---|---|---|
| 1. Investigate | Determine need and ownership; verify facts, decisions, governing constraints | Problem and design basis understood |
| 2. Discuss and write | Discuss in rounds and record confirmed contracts incrementally; use temporary notes while not suitable for drafting | Draft matures |
| 3. Finalize | Complete specifications and acceptance, self-check and confirm the whole design | Review-ready `Status: proposed` |
| 4. Review | The coordinator confirms with the user whether to review and who reviews; when arranged, `df-proposal-review` reviews independently and material findings are resolved; an explicit user skip records its basis | Ready for user decision |
| 5. Approve | User approves scope and selects Delivery; commit approved record | `Status: approved` |
| 6. Deliver | Route implementation; maintain explicitly authorized adjustments | Evidence matches authorization |
| 7. Close | Migrate after full delivery and user acceptance; handle supersession | `Status: implemented` |

Rejection and archiving follow the lifecycle rules. A Proposal carries no Plan/Task execution state; the agent never approves on the user's behalf.

## Investigate and discuss the solution

For a new Proposal investigation or discussion, read `references/discussion.md`; select applicable domains from `references/practices.md`. For a new Proposal or material revision, proactively investigate and raise evidence-based open decisions without waiting for the user to prompt discussion. Verify settled decisions and contracts without asking again; draft directly when no material choice remains.

### Investigate the basis

- Establish user goal, actual problem, and affected scope; distinguish the need from the user's initial suggested solution.
- Read applicable AGENTS.md, product PRD/architecture DESIGN, project main DESIGN, affected module DESIGNs, companion contracts, and any glossary; follow binding document relationships upward.
- Before drafting any new Proposal, search for related Proposals on the same decision, mechanism, or contract within the affected scope. Compare them with present-state DESIGN, code, and tests. Use still-effective implemented Proposals as authority and archived records only as history. For each intended supersession, link the earlier Proposal in the new `## Design Basis` and identify the specific clauses to replace or retire and the clauses that still apply. Leave the older records untouched. See the [supersession guide](references/supersession.md).
- Identify responsibilities, dependencies, interfaces, rules, and invariants to preserve. Name changed existing decisions, reasons, impact, and surviving constraints for the user to decide. Expose conflicts between settled design and code with evidence.
- Verify critical technical feasibility; do not claim readiness on an unverified material premise. For cross-project changes, establish independent delivery and integration-verification boundaries under `references/specification.md`.

### Domain modeling and decision discussion

- Clarify domain concepts, canonical terms, relationships, responsibilities, state ownership, and business rules. Surface ambiguity, overlap, and conflicting definitions.
- Test the solution against concrete normal, failure, and boundary scenarios; probe conditions that would change outcomes.
- Build a decision tree and settle upstream decisions first. Ask only independent questions whose prerequisites are settled. Prefer one question at a time; if you group them, ask no more than three.
- Number questions, state the decision, meaningful tradeoffs, recommended answer, and reason. Prefer questions a simple "yes" can confirm; investigate verifiable facts yourself.
- Wait for answers after each round, establish which decisions are actually settled, and recompute downstream questions. Unanswered or ambiguous decisions remain open. Capture decisions, necessary rationale, terms, and unresolved questions as they emerge.
- Turn each user-confirmed batch into concrete specifications and update the draft or temporary decision notes as directed by the discussion guide; do not wait for the entire discussion to end.

Review readiness: all material decisions and applicable contracts are settled, key scenarios and feasibility have answers, and risks are addressed. Reconcile the full draft and confirm shared understanding without repeating explicit confirmations. Return to discussion for unresolved material choices instead of inventing answers.

## Write the Proposal specification

Before writing, read `references/specification.md` and `references/lifecycle.md`; use `templates/proposal-proposed.md`. Write confirmed target contracts incrementally without assuming answers to open choices; integrate and check the whole draft at finalization.

### Body structure

| Section | Requirement |
|---|---|
| Problem | Problem, impact, and change goal |
| Design Basis | Applicable design authorities, inherited constraints, explicitly changed decisions |
| Proposal | Determinate target solution, scope, and new or changed contracts |
| Bespoke sections | Organize by actual domain; elaborate interfaces, state, migration, etc. where needed |
| Design Decisions (optional) | Final choices and rationale with lasting value |
| Acceptance criteria | Observable or inspectable completion conditions |

Keep fixed headings in English and body prose in the user's preferred language. Organize by user scenarios and domain concepts, not a mechanical technical outline. File inventories and implementation tasks are not a solution. State exclusions and preserved behavior, reference unchanged contracts. When a link leaves this repository, write it in the space-root-anchored form from `references/lifecycle.md`, so it still resolves from a worktree checkout. An optional `## References` section holds only reference sources outside this project — external protocol specs or vendor API docs, external projects or materials researched, and reference materials in other repositories within the space (noting briefly what each contributed). Never repeat this project's own DESIGN documents or Proposals here (they belong in `## Design Basis`), and never link this project's source code, tests, symbols, commits, Issues, Plans, or file inventories; omit the section when none apply.

### Contracts and decisions

Use the five-point coverage standard in `dev-doc-master/references/design-project-guide.md` for material capabilities and flows: actor/trigger, collaboration/sequence, permissions/invariants, state/side effects, complete failure outcomes/recovery. Specify applicable concrete contracts under `specification.md` and `practices.md`; design principles do not replace specifications. Do not require irrelevant headings.

Record the choice itself in the target solution. Separate rationale is useful when a choice is costly to reverse, puzzling without context, and involved real tradeoffs. Rejected alternatives are not implementation options. Eliminate avoidable risks, make mitigations verifiable contracts, and explicitly seek user acceptance of material residual risks and costs. Omit resolved discussion that adds no lasting value.

### Write the verification approach before review

Before finalizing the design, write down what to check for each important change, how to check it, who runs the check, and what counts as passing. Use the project's verification design and `rules/testing.md` to pick the least costly method that proves the result. Agents run automatable checks. Reserve a small set of checks that require human judgment for the user. Use the [verification design](references/specification.md#verification-design) to specify the scenarios, layer, ownership, and reuse, update, or addition of durable cases for important lasting contracts; explain one-off checks. Exact files and commands can wait until implementation, but expected results, pass criteria, and required reusable verification assets cannot.

Check that the goal, design, authorization, and acceptance agree. The coordinator then asks the user whether to review and who should review; when arranged, send the proposal to `df-proposal-review`. Without a reply, wait; never send it automatically or treat silence as consent to skip. After review passes or the user explicitly skips it, the user still approves the proposal. Reviewers record two kinds of verdicts; approval and acceptance remain separate user decisions:

| When | Record | Purpose |
|---|---|---|
| Before implementation | Header `Review`; details in `## Review` | Review the design and verification approach. Remove details at user approval and keep the header result. |
| After implementation | Header `Verification`; details in `## Review and Verification` | Review the actual result and verification evidence. Remove details at user-authorized closeout and keep the header result. |

New proposals and Plans start with both fields as `PENDING`; an approved record awaiting verification also keeps its implementation value as `PENDING`, and both results stay through closeout. The reviewer records the actual `PASS / REVISE / BLOCK — YYYY-MM-DD` and basis; implementation review also states the version, checks and unverified items. Only the pre-implementation `Review` may be `SKIPPED — YYYY-MM-DD` with explicit user authorization and a retrievable basis. Work started from an approved Proposal or a Plan requires independent implementation review; `Verification` cannot be `SKIPPED`. Resolve and verify Blockers, and correct or obtain user acceptance of Warnings. When all findings are disposed of and required verification passes, the coordinator finalizes the stage header as `PASS` at approval or closeout without rewriting the reviewer’s original verdict. The user confirms any necessary re-review or reviewer change. Keep the latest detail for each stage; for a partial delivery place `- **Scope**: partial — <covered scope>` after `- **Verdict**:` and keep whole-proposal `Verification` as `PENDING` until full delivery passes. A source-free small fix the user directly assigns in a regular project does not require independent review when it also updates these documents; Issue Direct review and evidence follow `dev-flow`. Existing fields record actual reviews: `PENDING` is not an exemption, and `SKIPPED` records an explicitly authorized pre-work skip.

### Status governs design decisions only

`Status` tracks the lifecycle of the design decision (proposed / approved / implemented / rejected); it never describes implementation progress. Whether and how far work has progressed belongs to Plans and the Flow Graph, not to the Proposal.

### An umbrella Proposal does not copy its children's status

An umbrella Proposal that governs several child Proposals records only the authorized scope and dependency order, never the children's statuses — a copied status is a second source of truth that disagrees as soon as anyone edits one side. The umbrella status changes in exactly two places: `approved` when the user approves the overall contract, and `implemented` when every child Proposal in the authorized scope has been delivered and verified. Nothing changes in between.

Attach that check to an action: **each time a child Proposal closes out its delivery**, check whether every child listed in the umbrella's authorized scope is now `implemented`. If all are, propose moving the umbrella to `implemented`; otherwise leave it alone. Do not rely on remembering to synchronize, and do not record progress in the umbrella.

## Ownership, path, and lifecycle

Read `references/lifecycle.md` for creation, approval, migration, or link maintenance; it owns complete fields and operational details.

- Product: `docs/products/{product}/proposals/`; project: `projects/{project}/docs/proposals/`. Ontology is a project at `.wopal/docs/proposals/`. Each project Proposal authorizes only its own project. A product-level Proposal coordinates a multi-project goal, with separately written and approved child Proposals for each project; references express dependencies, not write authority.
- Cross-project links anchor at the space root and descend through space-level names (`projects/`, `docs/`, `.wopal/`, `labs/`, `scripts/`); never jump straight to a sibling repository name, which breaks in a worktree checkout. The checker rejects an unanchored cross-project link, so this is enforced rather than remembered. The exact shape is in `references/lifecycle.md`.
- Path: `<proposals-root>/{lifecycle}/{class}/yyyy-mm-dd-<slug>.md`. Use the first-proposed date, lowercase kebab-case slug (2–4 words), and retain the filename on migration.
- Closed classes: `feature`, `bug-fix`, `simplification`, `architecture`, `process`, `testing`.
- A new Proposal requires a title, standalone `Status: proposed` line, `Class`, and `Created`; no centralized index or separate execution progress fields.

| Directory | Status | Entry condition |
|---|---|---|
| proposed/ | proposed | Unapproved draft or finalized proposal awaiting approval; readiness follows the discussion guide |
| proposed/ | approved | Explicit user approval; authorization fields recorded |
| implemented/ | implemented | Full delivery, user acceptance, and explicit authorization to close |
| rejected/ | rejected — reason | The user explicitly abandons the entire undelivered Proposal |
| archived/ | implemented | Superseded or no longer effective; add the Archived date and freeze only at the user’s explicit request |

Archiving does not introduce another Status. Rejection and record deletion are separate decisions under the lifecycle rules. Frozen bodies are not edited, fact-synced, or checked for outbound links.

## Approval and delivery

Check approval conditions under `references/lifecycle.md`. Do not approve an unfinished specification or acceptance criteria, even when review is skipped. Once the user approves, confirm the approved text is the version the current `## Review` covers. After a material revision, the old verdict does not stand for the changed text; the user decides whether to re-review (and who reviews) or to skip pre-implementation review with its basis recorded (authorizing party, scope, and basis). Either way the user still approves explicitly. Then add `Approved: YYYY-MM-DD — <approver>`, `Authorized scope` (including explicit exclusions), and `Delivery`; in the same change remove the detailed `## Review` section at the end. Set approved and retain the proposed path. The final `Review` is `PASS` after review findings are resolved or `SKIPPED` for an authorized pre-implementation skip; keep the retrievable basis.

### Re-reviewing after approval

After approval, update the goal or verification as the user directs. The user can request another review without changing the approved status, or explicitly ask to return to `proposed`; the user confirms any re-review and who performs it, and the coordinator may suggest candidates and prepare materials but never starts review or swaps the reviewer. Only an explicit return removes the authorization fields and pauses affected work until the new approval. Do not automatically return, re-review, or seek approval again; an old verdict cannot stand for a changed version.

While it is back at `proposed` the Proposal no longer authorizes implementation; work already started keeps its current state under the pre-acceptance rules and waits for the new verdict.

The user must choose `Delivery`:

- `direct`: no Plan split. Ontology uses the public `dev-flow` SOP and `ontology-evolution` isolation by default; use the registered checkout only with explicit user authorization. Ordinary projects follow their own worktree rules.
- `plan`: `dev-flow` organizes Plan/Task. Both ordinary projects and the ontology may use Plan when the user chooses it; the ontology Plan uses only a Proposal source and no Issue.

Help the user choose under the `dev-flow` delivery-mode guidance; never choose on their behalf. At approval, commit the approved Proposal alone on its owning integration branch as the later delivery baseline; follow the `dev-flow` delivery guide to preserve review details and record and save the Graph. Direct Proposal approval includes default registration unless explicitly deferred; apply the [formal delivery check](../dev-flow/SKILL.md#formal-delivery-check) before reporting approval and registration complete. Link related Plans, commits, review and acceptance evidence; do not copy progress tables.

### Maintain before acceptance

The current approved Proposal governs the authorized change; implementation must not autonomously change decisions, scope, or acceptance. Explicit user decisions during testing or validation authorize adjustments without repeated approval.

Integrate changes into the existing scope, design basis, target solution, acceptance, and affected rationale and residual risks, preferably before code changes or before delivery if already implemented. Keep the path, approved status, and delivery baseline; the controller coordinates Plans and shared files. Replace superseded content rather than appending parallel designs or a process log.

### Migrate after acceptance

Only after full approved delivery, user acceptance, and explicit permission to close, move to implemented, change Status and use `templates/proposal-implemented.md`: Proposal → Decision, preserving Design Basis and important rationale. `## Consequences` carries only the material residual risks and costs that still constrain future work — never acceptance logs, test or gate results, or restated delivery. Remove planning-era headings and prose, and remove `## Review and Verification` while keeping the final `Review` and recording `Verification: PASS`, with retrievable disposition and pre-implementation skip basis. Keep the details for partial deliveries or while awaiting authorization to close.

In the same delivery, synchronize affected present-state DESIGNs and glossary, link the implemented record inline from the DESIGN sentence whose behavior it justifies, and repair inbound links. Partial delivery stays approved. Completing one Plan cannot migrate the entire Proposal.

### Consolidation and pre-integration closeout

Do not decide whether to consolidate or rewrite an old decision before full approved scope, independent implementation review, and user acceptance. The default is a separate `implemented/` record with precise supersession and survival links. To absorb the new decision into an active `implemented/` record, name the target and content to retain and obtain explicit user confirmation. During delivery closeout, preserve effective decisions, necessary rationale, residual risks and costs, and repair all affected inbound links. Identify the absorbed Proposal, actual user approval and acceptance evidence, and relevant Git versions in the delivery commit or existing evidence. Frozen archives stay untouched and active records must not declare conflicting decisions. Delete an absorbed record only with separate authorization, preserved unique content, and repaired inbound links. Closeout or consolidation does not authorize archiving; review the older records and recommend archiving under the [supersession guide](references/supersession.md).

Before integration or finalizing closeout, the controller applies the lifecycle check to the actual `reviewCommit`-to-closeout diff, decision and traceability preservation, and applicable document gates. After implementation review of that work, passing documentation-only closeout does not repeat the full implementation review. Verify the direct impact of bounded follow-up changes without automatic re-review; handle material changes and necessary targeted re-review under `dev-flow`. Explicit abandonment of the entire undelivered Proposal leads to `rejected`; removing a single node does not. Preserve delivered decisions and evidence; do not automatically roll back or remove process artifacts.

## Maintain and supersede implemented Proposals

Read `references/supersession.md` when an implemented decision is involved.

- Fact-only drift: decision, defaults and boundaries unchanged; synchronize facts and links in place in the same delivery.
- Partial supersession: create a new Proposal and link the old record from `## Design Basis`; keep old decisions intact until full delivery and acceptance, then cross-link both ways and state superseded and surviving parts.
- Full replacement: once the new Proposal is fully delivered and accepted, recommend archiving the old record. Archive only the records the user explicitly authorizes. Otherwise retain the old record and mark it superseded with a link to current authority. Consolidation followed by deletion follows separate authorization rules.
- An implemented decision cannot move back to proposed or be rewritten into a different decision. Archiving adds only the Archived date and repairs external inbound links; the archived body is permanently frozen.

Effective decisions remain in `implemented/`. Do not automatically archive or delete a record because the work is over.

## Verification and handoff

After each write or state transition, run (path relative to this skill):

```bash
python3 scripts/verify-proposals.py <proposals-root>
```

For a newly written or newly changed proposal, check the two review fields and their consistency with retained details using the new-format check: `python3 scripts/verify-proposals.py <proposals-root> --require-review-fields <proposal path resolved from cwd>`; do not bulk-backfill old documents. For moves or deletions, search inbound links as described in lifecycle and use repeatable `--link-scope <docs-dir>` to check consumers; links to the ontology are checked in the snapshot under review. A correctly anchored target elsewhere that cannot be seen in the current layout is a warning for manual verification. Exit 0 proves snapshot format and link validity, not design correctness, historical integrity, human approval, or authorized skipping.

Independent review belongs to `df-proposal-review`; the coordinator first confirms with the user whether to review and who reviews, the reviewer writes their own record, and the coordinator neither transcribes it nor starts review or swaps reviewers on their own. Route delivery through `dev-flow` and its public SOP, with implementation quality under `df-implement`. This skill owns Proposal discussion, writing, authorization records, and lifecycle maintenance only.

## Reference index

| File | When to load |
|---|---|
| `references/discussion.md` | Solution investigation/discussion; decision tree, domain modeling, discussion technique |
| `references/practices.md` | Select applicable domain-specific contract coverage |
| `references/specification.md` | Author or materially revise a Proposal; specification, risk, acceptance, self-check |
| `references/lifecycle.md` | Creation, approval, migration, rejection, archiving, link maintenance |
| `references/supersession.md` | Fact synchronization, partial or full supersession of implemented Proposals |
| `templates/proposal-proposed.md` / `templates/proposal-implemented.md` | Creation and post-acceptance migration |
