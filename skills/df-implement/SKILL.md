---
name: df-implement
description: >
  Implement approved Proposals, authorized Plan tasks, explicit Issues, or direct requests within settled design, including coding, tests, bug fixes, and synchronization of affected designs and rules.
---

# df-implement — Implementation Discipline

You are doing **implementation work**. Deliver the requested change with the smallest reliable, verifiable code change that stays inside the design and task boundaries, keeping code, tests, present-state DESIGN and all affected engineering rules consistent within one delivery.

## Authorized input sources

This skill accepts exactly one of four authorized sources and binds to no Plan state machine:

| Source | What you receive | Scope authority |
|---|---|---|
| Approved Proposal (`Delivery: direct`) | The proposal path, its `Status: approved`, and its target design and scope in `## Proposal` | The scope the approved Proposal covers |
| Explicit Issue | An issue describing a defect or task inside a settled design (ordinary projects only) | The issue description itself; an Issue never authorizes a design change |
| Explicit user request inside settled design | The user's explicit instruction, the settled design it stays inside, and the workspace the controller prepared | The requested change within the unchanged settled design; no Issue, Proposal, or Plan threshold |
| Plan Task (optional) | An authorized Plan task, its source, verification and constraints | Task definition within its source authorization |

For a Proposal-driven delivery, the current approved Proposal is the sole target authority for the authorized change; existing design constraints not explicitly changed remain binding. Plans organize execution. An Issue authorizes a task within settled design and never authorizes a design change. A direct user request authorizes only work that stays inside settled design; route design changes back to `df-proposal`. The ontology also accepts explicit user requests within settled design, never Issues; an ontology Plan Task still comes only from an approved ontology Proposal. Route by the actual source, never by guessing from file names. If you cannot say which authorization covers this change, stop and ask the controller before writing code.

**Plans already in flight** keep their existing contract: DESIGN defines the target, the approved Plan defines the delivery scope, implementation builds it. Do not retroactively rewrite an in-flight Plan or its tasks to the present-state documentation rules; retain the legacy target contract, while applying the applicable present-state documentation and rule quality requirements to affected artifacts.

## Review and verification by delivery path

For ordinary projects and the ontology, a directly assigned optimization, fix or maintenance task within settled design without a Proposal or Issue source requires authorization and verification, without mandatory independent review. An approved Proposal or an explicitly authorized ordinary-project Issue, Direct or Plan, requires formal delivery registration and independent implementation review and verification. Determine the actual source, not the size of the change. Before starting formal delivery, apply the [dev-flow formal delivery check](../dev-flow/SKILL.md#formal-delivery-check); return omissions to the coordinator or correct them under existing authorization. Choose verification by impact and project rules; required checks still apply when independent review is not arranged.

## direct mode starts in an isolated worktree

For the ontology, the `dev-flow` controller prepares isolation with `ontology-evolution` or uses the explicitly authorized registered `.wopal` checkout. Do not load ordinary-project `git-worktrees`; the ontology never uses Issues, and an ontology Plan only comes from an approved ontology Proposal with `Delivery: plan`.

For ordinary projects, when implementing an approved Proposal (`Delivery: direct`), an explicit Issue, or an explicit user request inside settled design, **load the `git-worktrees` skill and create an isolated worktree and feature branch before writing any code**. Never implement directly on the main (integration) branch by default — isolation keeps half-finished work off the main branch and out of parallel agents' way. If the controller has prepared and recorded a workspace for an explicit user request inside settled design, reuse that assigned workspace. A small fix in a regular project does not need an invented Issue, Plan, or Flow Graph node.

For an approved Proposal, confirm its approved revision is committed on the integration branch that will serve as the worktree base. If the proposal exists only in the working tree, commit it first, then create the worktree from that commit.

Skip creating a new worktree in three cases:

1. The user explicitly asked for the change on the main/current branch;
2. The controller (such as `dev-flow`) already created and assigned an isolated worktree — reuse it, do not nest another one;
3. Fixing a blocking issue discovered during acceptance of an active worktree (product bug, UX flaw, missing scaffolding, or broken dev/verification script) — commit the fix separately in that same worktree instead of spinning up a second one.

The isolation branch's starting point is the delivery baseline; record it as `<delivery-base>` in your report and hand it to the delivery gate and the implementation review. When that branch is integrated into the trunk, use a squash merge, and keep the branch's own commits only when the user explicitly chose to preserve them.

## Start from the approved verification approach

Run every automated check agreed in the current proposal or implementation arrangement. Record the commit checked, commands, actual results, and unfinished checks. Report incomplete tasks or missing required checks to the coordinator rather than calling the work done. The agent responsible for integration runs the project's full local verification on the commit that actually landed; the work branch's results do not replace it.

## Synchronize delivery artifacts

Complete the following in one delivery, in order:

1. Implement code and tests and verify the authorized target; when the project has a verification design, follow it to synchronize regression tests and scoped check mappings in the same delivery, or fall back to `rules/testing.md` when absent. Reuse, update, or add agreed durable verification scenarios in the owning project's versioned test suite, including cases, necessary fixtures, and executable entry points/scoped mappings in the same delivery for commit by the existing responsible controller; real-environment targeted cases may run separately on demand. Temporary verification scripts and per-run logs cannot replace agreed durable cases; explain one-off checks or sufficient existing coverage in delivery evidence.
2. Load `dev-doc-master` and synchronize affected project/module present-state DESIGNs with the actual implementation. They describe implemented behavior, not future targets. Synchronize affected canonical terminology in an existing or needed `GLOSSARY.md` according to `dev-doc-master/references/glossary.md`, from verified delivered behavior. Pure internal changes that leave documented facts and terminology intact need no document edit.
3. Load `space-master` to audit affected rules at every applicable tier (project, module, directory, documentation, etc.), correcting stale constraints and strengthening necessary durable rules against the resulting design. All affected documents and rules must meet their owning skill's SOP and quality standards and agree with one another; do not manufacture edits for ceremony.

Parallel tasks only edit artifacts inside their authorized write set. The controller coordinates shared main DESIGNs, shared glossaries and companion headers, shared rules and Proposals. Report out-of-set drift for resolution before delivery.

## Mechanical gates at the delivery exit

Before closing a delivery, run the checkers that match what you actually changed and put the real output into the `DESIGN Sync` block:

**Doc gate** — when the project's docs directory exists and is governed by `dev-doc-master`, run from the **project worktree root**:

```bash
python3 <skill-dir>/dev-doc-master/scripts/verify-docset.py <docs-dir> --main DESIGN.md --check-sync --base <delivery-base>
```

`<skill-dir>` is the directory where skills are actually installed (resolved by the space assembly), and `<docs-dir>` is the project docs directory relative to the project root — both must resolve; never copy the example path verbatim.

- When the delivery spans multiple commits or lives on a standalone working branch, **pass `--base` pointing at the Git baseline that covers the whole delivery** (the `git-worktrees` isolation branch start, the Flow Node `worktree.baseCommit`, or the recorded delivery base commit). Omitting `--base` makes the script check only the last commit and lets earlier out-of-sync commits slip through — the most common failure shape of multi-commit deliveries. Only a single uncommitted working-tree change may omit `--base`.
- `--check-sync` is the doc gate's switch: every governed delivery carries it, including pure internal refactors. `--pure-refactor` is recognized by the checker only when `--check-sync` is on — passing it alone runs no gate at all. For a pure internal refactor that touches no docs, run `--check-sync --base <delivery-base> --pure-refactor "<reason>"`: the gate executes as usual, and `--pure-refactor` only exempts the code change from the DESIGN-sync requirement while putting the reason on record for review. Using it to wave through a delivery that actually changed external behavior is treated as a contract violation in review.
- Do not modify `verify-docset.py` itself and do not build a substitute; when the check fails, go back and fix the docs — not the script.

**Proposal gate** — when the delivery touches business Proposal content or lifecycle, **load `df-proposal` on demand** and run:

```bash
python3 <skill-dir>/df-proposal/scripts/verify-proposals.py <proposals-root> [--link-scope <docs-dir>]...
```

`<skill-dir>` resolves the same way; `<proposals-root>` is the business's actual proposals root (product-level `docs/products/<product>/proposals/` or project-level `projects/<project>/docs/proposals/`), not wherever happens to be convenient. When a Proposal move, deletion, or rename can break links from external docs, pass each affected docs directory to `--link-scope` (repeatable), sized to the real reference scope.

**Proposal sync** — Apply `df-proposal`'s `references/lifecycle.md` and `references/supersession.md` to authorized adjustments, fact synchronization or migration. Migrate only after full delivery and user acceptance. The controller coordinates shared files.

**Quality gate** — when the project has a verification design, treat it together with `AGENTS.md` entry points as the daily guide; otherwise follow `rules/testing.md` to run the quality gates for the change (lint, format, typecheck, static test/architecture checks, plus the tests covering what you changed), and put the real command, candidate baseline, runtime environment, actual results, and `Not Verified` items in the report. Scale the scope to the change: run the layer matching the affected contracts first, and widen toward the project's full local replica only when shared foundations change or boundaries cross modules; the project's rules and verification design own that ladder — do not restate or invent it here. After dynamic scoped runs, inspect actual output to confirm new or expected tests genuinely executed (never substitute a green full suite or static listing for scoped verification). A gate that first runs in `pre-commit` or CI has run too late: the implementer verifies the change, not the hook.

**Rules gate** — apply the applicable `space-master` quality checks and verifiers to affected rules at all tiers and report actual results. Testing follows the resident `rules/testing.md`.

## Read before writing

Before editing, understand:

- the current task and acceptance criteria;
- the Task's authorizing source and `Design Source` when present (legacy Plans retain the Active DESIGN contract);
- for any Proposal-driven delivery: the approved target, scope and exclusions in `## Proposal`, acceptance and verification design, `Design Basis` (if present), governing architecture, applicable DESIGNs, companion contracts and glossary; independently follow applicable constraints not explicitly changed, including for Proposal-derived Plan tasks;
- for an Issue: the issue's scope and applicable settled design contracts and vocabulary;
- the Task's `Pre-read`, `Interface`, and `Constraints` when present;
- the relevant call path and callers;
- the current and parent `AGENTS.md` rules, plus the project verification design (such as the verification sub-design linked from main DESIGN or `AGENTS.md`).

If you still cannot explain why the proposed change fits the current code, design, and task, keep investigating instead of guessing.

## Minimum implementation order

While preserving design, Plan, correctness, and tests, prefer the simplest option in this order:

1. If the task and acceptance do not require it, do not add it.
2. Reuse an existing function, module, or pattern in this repo when one already fits.
3. Prefer the language standard library when it fits.
4. Prefer built-in platform or runtime features when they fit.
5. Reuse already-installed dependencies when appropriate.
6. Prefer simple direct code over new abstractions, wrappers, or dependencies.
7. Add new structure only when the earlier options are not enough.

A new dependency needs a clear reason why existing options fall short. “Minimum” means leaving no unnecessary code or structure behind after all requirements are met—never doing less than required.

## Clean up orphans your change creates

When your change replaces or removes a function call, a module import, or a package usage, check with `rg` whether the old function, file, or dependency now has **zero references** in production code. If nothing in production uses it anymore, delete the dead function or file, delete tests that only covered that dead code, and remove the unused package from the dependency manifest in the same change. Cleaning up orphans created by your own edit is finishing the job, not scope creep.

## Do not drift from design or task

Do not autonomously change:

- the approved Proposal target, decisions (including module ownership and dependencies, interfaces, behavior, state, failure and risk-control contracts), scope and exclusions, and acceptance criteria; unchanged governing constraints, including for Proposal-derived Plan tasks; the settled design constraints of an Issue or legacy Plan;
- the behavior, scope, boundaries, interfaces, or acceptance criteria of an authorized Plan;
- anything the user explicitly required.

You may decide:

- file layout, internal APIs, and helper decomposition inside the stated boundaries;
- concrete implementation technique;
- test implementation details.

Do not expand scope, bundle unrelated refactors, fix unrelated bugs, or weaken acceptance criteria to make tests pass.

A few easy-to-misjudge boundaries:

- A pre-existing bug unrelated to the current task: record it in `Notes/deviations`; do not fix it on the side.
- The root cause belongs to the current problem, but the fix would exceed approved scope: stop and return the scope decision.
- The Plan did not name a test, but the code reveals a real edge case: add the test and report it.
- Adding or upgrading a dependency: first explain why existing capability is not enough, and list it explicitly in the report.

### Align code with the domain model

Use the applicable settled design, domain glossary and approved target design to align business-related module boundaries, directories, packages, types, interfaces, identifiers and responsibilities with canonical domain concepts and their relationships. A confirmed mismatch in naming, meaning or responsibility is a code-quality defect even when functionality works. Do not derive domain concepts from legacy implementations or force domain terminology onto general technical infrastructure or ordinary local variables. If domain definitions are unclear or design authorities conflict, return the design decision instead of guessing at a defect.

- During implementation, inspect domain mismatches and existing `FIXME(domain-alignment):` markers in the affected code and direct dependencies. Fix and verify defects that can be safely corrected within the authorized scope and write set in the current delivery; do not introduce new domain mismatches.
- For a confirmed historical defect that is unsuitable to fix now, leave a searchable marker at the affected code location within the authorized write set, stating the actual mismatch, correct domain concept or responsibility, reason for deferral, and condition and direction for correction. Outside the write set, report the location and equivalent information to the controller for coordinated marking or correction. Update an existing marker instead of duplicating it for the same defect.

```text
// FIXME(domain-alignment): <actual mismatch and correct domain concept/responsibility> — <reason for deferral; correction condition and direction>
```

- When later work touches the affected code, reassess the correction conditions, fix what can be fixed, and remove resolved markers after verification; retain and update markers for defects that still need deferral. Include newly discovered deferred defects and marker locations in the delivery report's `Notes/deviations`; do not create a duplicate debt register.
- A marker neither accepts a defect nor expands authorization, and never substitutes for required fixes, acceptance or safety requirements. Follow the authorization rules below when a correction changes public contracts or architectural decisions or exceeds authorized scope. Do not start a repository-wide refactor merely because a historical defect was found.

### Authorization conflicts and user adjustments

If automated implementation needs a change to the target, scope or acceptance criteria, stop affected work, explain the concrete conflict and impact to the controller or user, and resume after the decision. Present-state DESIGN differing from the explicitly authorized new behavior is not a conflict; synchronize it after implementation. A design question left materially undecided, conflicting authority, or a need to change an inherited constraint outside the approved scope is not an implementation detail: return it for decision rather than choosing an alternative or weakening the contract. Legacy Plans retain their prior design-source contract.

For explicit user-authorized adjustments during testing or validation, follow the pre-acceptance maintenance rules in `df-proposal`: integrate the decision into the current Proposal preferably before implementation, or before delivery if already implemented. The controller coordinates Proposal and shared document edits in delegated work. Do not ask for approval again or add workflow states.

## TDD

For changes to public commands or user-facing workflows, read the project's verification design (when present) and applicable `AGENTS.md` acceptance contract first. Honor the Proposal's verification boundary and applicable testing rules. Map each new or changed user behavior to an observable outcome, meaningful failure case, and state-safety invariant; check whether existing tests actually prove those outcomes, and synchronize regression tests and any required scoped check/scenario mapping in the same delivery. Internal unit or mocked collaboration tests prove only their own boundary. When they cannot prove a user can complete the task through the real public entry point, add end-to-end verification of the complete journey, using isolated resources, controlled doubles, or exclusive external test services configured as the task requires. Report the test layer, executed commands (with evidence that expected cases actually ran), observed result, `Not Verified` list, and CI ownership to the controller; a test filename, zero-case pass, or green suite alone is not acceptance evidence.

Follow the project verification design (or `rules/testing.md` when absent) for TDD and risk-appropriate verification. A Plan TDD field must agree with `rules/testing.md`. Remove tests protecting only removed behavior and retain useful regression coverage. A `wopal-plan/v1` Plan keeps Task definitions and `- [ ] Done` / `- [x] Done` progress in the Plan document itself; the implementer reports verification commands and evidence but does not edit the Plan.

For a dev-flow Plan, determine the real verification commands for relevant Tasks during implementation and return them in the completion report; the implementer does not edit the Plan document, tick Task checkboxes, or record acceptance. For the Direct/Issue route, return the verification commands and results in the report's `DESIGN Sync` block (see below) for the controller to re-verify.

## Bugs: fix the root cause

A bug report usually names a visible symptom. Trace all callers and shared code paths, then fix the single place where the problem actually starts so every caller is fixed at once.

Do not scatter workarounds across callers to hide a shared bug. If fixing the root cause exceeds the current task scope, stop and return the scope decision to the controller.

## Never remove these for brevity

A smaller diff never justifies cutting:

- input validation at trust boundaries;
- error handling that prevents data loss;
- security checks;
- behavior explicitly required by DESIGN, Plan, or the user.

Correct first, simple second.

## Mark deliberate temporary simplifications

If a deliberately simple solution has a known limit (such as in-memory storage or a full scan) that is fine for the current scope, leave one searchable comment:

```text
// simplified: <what was simplified> — <when and how to upgrade>
```

Use this only when there is a real known limit, not on ordinary code.

## Work in small batches

For long tasks, work one Task or one small feature at a time: **implement → verify → report → next batch**. Each batch must be independently verifiable. Record real command outputs right away instead of reconstructing them from memory at the end. When an outer workflow owns git commits and progress files, do not write those states yourself.

## Reports must be verifiable

Return a short report to the controller/requester:

```text
Done: <what was completed>
Touched: <actual files changed>
Verified: <real command> → <real result>
DESIGN Sync: <required, see rules below>
Task Verification Commands: <real commands for relevant Plan Tasks>     # for dev-flow Plan Tasks
Skipped: <explicitly skipped work and why>        # only when applicable
Notes/deviations: <boundary notes or deviations>  # only when applicable
```

Do not replace commands and results with “should be fine” or “tests are green.” Report failures as failures.

**`DESIGN Sync` is a required block** the controller uses to close out the delivery; a report missing it, or with it empty, comes back as incomplete. Fill it to match what actually happened, every line backed by real evidence:

```text
DESIGN Sync:
  Worktree: <worktree and branch used; the default isolation tree for direct, the controller-assigned tree for Plan>
  Delivery base: <Git baseline covering the whole delivery (isolation branch start, Flow Node `worktree.baseCommit`, or recorded delivery base); a single uncommitted change says working tree>
  Gates: <verify-docset.py --check-sync --base <base> real result (pure refactors add the --pure-refactor reason); plus verify-proposals.py real result when a Proposal was touched, and applicable rule quality checks>
  Docs synced: <synchronized Proposal, present-state DESIGNs, glossary, rules at all affected tiers, and corresponding facts; explain when no change is needed>
  Drift report: <documentation drift found outside the write set, reported not edited; none if nothing found>
```

Three typical fills: a Direct isolated delivery records the worktree, the branch-start baseline, and both gate outputs; a Plan Task records the controller-assigned worktree and the Task scope (Task verification commands still listed separately per the Plan); a STOP conflict records only the conflict evidence and the decision being awaited, no gate results. For in-flight legacy Plans, record ownership stays with the Plan itself — this block does not reassign Plan Done; new `wopal-plan/v1` Plans keep Task definitions and `- [ ] Done` / `- [x] Done` progress in the Plan document itself.

## Decisions outside implementation

Formal delivery hands over the actual source, delivery node, worktree, branch, applicable document path, delivery candidate and verification evidence so the coordinator can ask the user to confirm independent review and verification arrangements under [dev-flow review record location](../dev-flow/references/delivery.md#review-record-location). Implementers do not write review records. For Issue Direct, hand over the source and node without inventing a document. For a source-free small direct fix, return the changes, evidence and applicable `DESIGN Sync`; do not invent a Proposal, Plan, node or review record.

Do not autonomously decide product requirements, expand approved scope, rewrite approved targets or acceptance requirements, or issue the final review verdict while acting under this skill. When delegated by a controlling workflow, also do not commit code or update Plan/progress records; return the implementation and evidence to the controller. Stop and return higher-level decisions to the controlling workflow. A delegated implementation agent submits code, tests, documentation changes inside the authorized write set, and verification evidence — never approvals, never a self-signed task completion, never Plan Done records; the controller verifies and writes those back.
