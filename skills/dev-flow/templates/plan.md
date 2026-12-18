# {plan_name}

- **Format**: wopal-plan/v1
- **Project ID**: {project_id}
- **Source**: {source_locator}
- **Design Source**: {design_source}
- **Status**: proposed
- **Review**: PENDING
- **Verification**: PENDING

<!-- Keep Review and Verification from creation through closeout: the reviewer writes a real verdict as PASS / REVISE / BLOCK — YYYY-MM-DD; only explicitly authorized pre-implementation Review may be SKIPPED — YYYY-MM-DD with a retrievable basis; work organized with a Plan requires independent implementation review and the coordinator finalizes passing stages after findings are resolved. New drafts and approved documents awaiting review keep PENDING when no current conclusion exists. Remove the Review details at first approval; at user-authorized closeout, remove the Review and Verification details and keep both header results. An ordinary small fix does not need a Plan, and editing a Plan document with such a fix does not require independent review or change these validation rules. A Plan is one delivery, so partial-scope records belong to a staged Proposal, not to a Plan. Remove the template notes before use. -->

## Goal

<What this project should achieve in this delivery>

## Context

<Background the implementer needs. Cite the proposal or settled design without repeating it.>

## Interfaces

<Affected shared or public interfaces; use N/A if none.>

## Constraints

<Implementation constraints not already in the design; use N/A if none.>

## Verification

- <What to check across the delivery, who runs the check, how, and what counts as passing>

## Implementation

### Task T1: <task title>

**Design Source**: <proposal clause or settled DESIGN section this task implements>

**Behavior**:
- <Observable result>
- <Important failure or boundary result>

**Pre-read**: <Material to read before implementation; use N/A if none.>

**Interface**: <Changes specific to this task; omit if unnecessary.>

**Constraints**: <Constraints specific to this task; omit if unnecessary.>

**TDD**: <true or false; explain false briefly.>

**Verify**: <Command or observable pass criterion>

**Done**:
Actually touched files: <Coordinator fills this in after verifying the task.>
- [ ] Done

## Order and Parallel Write Sets

<!-- Use for multiple tasks or parallel work. List prerequisites and the files each task can change. -->

| Wave | Task | Agent | Dependencies | Write Set | Rationale |
|---|---|---|---|---|---|
| 1 | T1 | <owner> | None | <paths> | <reason for the arrangement> |
