---
name: dev-flow
description: >
  Use to coordinate development work when a feature request, bug, refactor, or project Issue comes in; when moving a proposal or Plan forward; or when arranging implementation review, user acceptance, integration, or closeout. For a standalone design, review, or implementation assignment, use the skill for that role.
---

# dev-flow — Development Workflow

Use this skill to coordinate implementation, integration and closeout. **The proposal says what to build, the Plan says how to organize the work, and the delivery record shows how far it has actually gone.** Each keeps its own facts. Scripts do not make decisions for the user.

## Identify the work first

Read the applicable design and engineering rules, then check how the system actually behaves. Proceed under the settled design only when it covers the whole request. An accident of the current implementation is not a design decision.

| Situation | What to do |
|---|---|
| Bug fix or internal change within a project's settled design | Proceed directly once authorized. Use a real Issue if there is one; do not invent one. Viewing, creating, or maintaining an Issue does not authorize implementation. |
| A design decision must be added, changed, or overturned | Use `df-proposal` to discuss and write the proposal. An Issue can record the problem, but it cannot authorize a design change. |
| Ontology bug or capability improvement | Start with an ontology proposal, not an Issue. Consult `ontology-evolution` for ontology-specific constraints. Routine synchronization and assembly maintenance keep their own authorization. |
| The goal, owner, or design basis is unclear | Investigate first. If a decision belongs to the user, state what needs deciding and wait before starting work. |

## Identify the delivery path first

Work started from an approved Proposal, whether `direct` or `plan`, or a regular-project Issue the user explicitly chooses to handle with a Plan, must go through independent implementation review and verification. The user decides whether to arrange pre-work review and who reviews. Only `direct` delivery omits the Plan.

Optimizations, small adjustments, bug fixes and Issue fixes the user directly requests in a regular project within settled design need authorization, implementation and verification, without a mandatory independent review, Proposal, Plan or Flow Graph record. Design changes still follow design rules. These directly assigned fixes require independent review only when the user arranges it. All implementation requires verification.

## Work started from a Proposal or a Plan: agree on the goal, then the arrangement

1. **Settle the proposal.** Use `df-proposal` to record the goal, scope, decisions, and verification. For each important change, say what to check, how, who runs it, and what counts as passing. The coordinator first asks the user whether to review it and who should review. When arranged, `df-proposal-review` independently reviews the design and verification approach. After it passes or the user explicitly skips it, the user still approves the proposal and chooses `direct` (no Plan) or `plan` (organize the work with a Plan). Without a reply, wait; never send it automatically or treat silence as consent to skip. Work within a settled design needs no invented proposal, but still needs an agreed way to verify it.
2. **Review the implementation arrangement when using a Plan.** Write a Plan from an approved proposal with `Delivery: plan`, or a settled-design project Issue for which the user explicitly asked to use a Plan. Describe the tasks, their order, who may change what in parallel, and how each result will be checked. Run the read-only Python validation for the applicable format, then the coordinator asks the user whether to review it and who should review. When arranged, use `df-proposal-review` to review the arrangement. After it passes or the user explicitly skips it, the user approves the Plan. This approves how to carry out the work, not the design a second time. Direct work has no Plan or Tasks.
3. **Record the delivery when it is queued.** Register an approved Direct Proposal or approved Plan as a `pending` Flow Graph node when queueing is authorized; do not ask again if approval includes queueing. Do not register drafts. Commit approved documents and Graph records in their owning repositories under the [Git checkpoint rules](references/delivery.md#git-checkpoints-for-delivery-records).

| Where to look | What it tells you |
|---|---|
| Proposal | The goal, design decisions, verification approach, and proposal status. |
| Plan | The tasks and checkboxes. `Status` is `proposed / approved / done`; check the linked delivery record to see whether implementation or validation is underway. |
| Proposal or Plan header | `Review` is the pre-implementation review; `Verification` records the independent implementation review and verification required for work started from a Proposal or a Plan. Both start as `PENDING`; approved work awaiting implementation review retains `Verification: PENDING`. Only `Review` may be `SKIPPED` with explicit user authorization. Keep final outcomes at stage closeout and remove details at approval or closeout. Passing review does not substitute for user approval or acceptance. |
| Flow Graph | One node per independent delivery: `pending` (waiting to start), `implementing` (in progress), `validating` (validation and integration), `done` (closed). Proposals and Plans are sources or linked documents, not nodes. |

Multiple approved Plans can share a node when they have the same project, source, workspace, implementation review, acceptance, and delivery. Keep different sources separate. Edges between nodes represent real delivery prerequisites; group membership and task checkboxes do not satisfy them. This applies to approved Proposals and Plans queued for implementation. Small fixes and Issue fixes the user assigns directly use their existing authorization and verification without a Flow Graph entry.

## Implementation: check the result before ticking the box

- Once prerequisites are met, verify the target branch and baseline, prepare the workspace, and record `implementing`. Isolate by default: use `git-worktrees` for regular projects and the Git guidance in `ontology-evolution` for the ontology. Work in the registered checkout only with explicit authorization.
- Use `df-implement` to implement the change, run the agreed automated checks, and update affected present-state designs and engineering rules. When work is delegated, the implementer returns changes and evidence; the coordinator verifies them before ticking tasks. For direct work, Plan work, and authorized small fixes, the coordinator commits each verified milestone locally without asking again. A local commit is not integration or release. Do not submit unfinished work or work missing required checks as ready for implementation review.
- Ask the user before changing the design, scope, or acceptance criteria. Update the proposal first, then the implementation, tests, affected Plans, and present-state design. An approved proposal or Plan can change at the user's direction. The user decides whether to review it again or return it to an earlier state; do not revoke approval automatically. Recheck the affected work and do not reuse conclusions that no longer apply.

## Review, integrate, and close

1. **Hand over implementation review.** Once implementation initiated by a Proposal or a Plan and its agreed checks are complete, record the actual candidate commit and enter `validating`. Report the candidate and evidence, confirm the reviewer with the user, and hand over. Reuse trustworthy results for the same content and applicable environment. Run only missing or invalidated checks and checks the project explicitly requires on a clean candidate; a commit alone does not require a rerun. Resolve and verify Blockers; correct and verify Warnings or obtain explicit user acceptance. The review stage can then pass. See the [code delivery guide](references/delivery.md) for review applicability and closeout records.
2. **Get user acceptance and authorization to integrate.** By default, the user accepts the change before authorized integration. Ask the user to perform only the small checks agreed in advance that need human judgment. If the user explicitly wants to accept on the target branch, pass implementation review first, then integrate, run verification on that branch, and ask for acceptance.
3. **Verify the commit that actually landed.** The agent responsible for integration runs the project's full local verification on that commit. Regular projects integrate into their target mainline; ontology work integrates into the registered space branch. An unmerged PR is not delivery. If a step fails, preserve the actual state and say how far the work got; do not mark it done or merge twice.
4. **Close only after the user says so.** Once all applicable checks pass and the user explicitly confirms acceptance and authorizes closeout, finalize the documents and commit the full Flow Graph snapshot containing `done`, then safely clean up the worktree, branch and temporary files, and finally remove the completed node and commit the updated Graph. Partial delivery does not move the whole proposal. If cleanup is blocked, retain the `done` node and the actual workspace evidence.

This workflow ends at integration, verification, and closeout. Releases and deployments follow each project's design and engineering rules. For a problem found after release, start at the development entry point again: decide whether it is a fix within the settled design or needs a new proposal.

## Read these when you need the details

| Task | Reference |
|---|---|
| Write a Plan, organize parallel work, or handle review, approval, and archiving | [Plan guide](references/plan-guide.md) |
| Prepare a workspace, verify, integrate, or resume unfinished closeout | [Code delivery guide](references/delivery.md) |
| Resolve Issue ownership, query, or update an Issue | [Issue guide](references/issue-guide.md) |
| Look up commands or recover from errors | [Commands](references/commands.md) and [Troubleshooting](references/troubleshooting.md) |
