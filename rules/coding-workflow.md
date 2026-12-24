---
trigger: model_decision
description: Use when coordinating development or choosing between the development, documentation, and space governance skills.
keywords:
  - 'coding workflow'
  - 'dev-doc-master'
  - 'space-master'
  - 'df-proposal'
  - 'dev-flow'
  - 'df-implement'
  - 'df-implement-review'
  - 'df-proposal-review'
  - 'proposal'
  - 'DESIGN'
  - 'PRD'
  - 'AGENTS.md'
  - 'cupdate-design'
  - 'cupdate-prd'
  - 'cupdate-proposal'
  - 'cupdate-agent-rules'
  - '开发流程'
  - '现状设计'
  - '设计文档'
  - '提案'
  - '工作流规则'
---

# How the development skills work together

## Coordinator and specialist roles

For a feature, bug, refactor, proposal, Plan, or delivery request, the coordinator starts with `dev-flow` and identifies the right step. Apply the same design-change test to ordinary projects and the ontology: direct work within settled design under explicit authorization without a Proposal or Issue source does not require independent implementation review; approved Proposals and authorized ordinary-project Issues use formal delivery registration and review. Design changes go through a Proposal. The ontology uses no Issues. The coordinator confirms who reviews whenever a review is arranged and carries out the applicable verification and closeout. Each specialist carries out the assigned part.

| Work | Skill |
|---|---|
| Discuss the design, write the proposal and verification approach, or maintain decisions | `df-proposal` |
| Independently review a proposal, Plan, or design document | `df-proposal-review` |
| Implement within authorization, run checks, and update affected docs and rules | `df-implement` |
| Review the actual change, verification coverage, and evidence | `df-implement-review` |
| Write or validate a PRD, DESIGN, or glossary | `dev-doc-master` |
| Manage the space, engineering rules, README, or external skills | `space-master` |
| Track ontology improvements or handle ontology operations, assembly, sync, and contributions | `ontology-evolution` |

## One record for each kind of fact

- The proposal records the design and `Verification`; the Plan records approval to start, `Verification`, and the tasks. Pre-implementation `Review` is optional and user-decided — omit the `Review` line when no pre-implementation review occurred, and never downgrade a passed `Review` after subsequent edits. On Proposal- or Plan-driven deliveries, independent implementation review and verification (`Verification`) are required, starting as `PENDING` until reviewed and finalized on closeout. Neither document duplicates workspace or implementation progress.
- Flow Graph records authorized deliveries: waiting to start, implementing, validating, or closed. Register approved Direct Proposals, approved Plans and explicitly authorized Issue Direct by default unless deferred; drafts stay out. Apply the unified `dev-flow` check to formal delivery records. Regular-project Issues belong to the project's own GitHub repository. Ontology work does not start from an Issue.
- The user decides approval, acceptance, integration, and closeout, and confirms whether to review and who reviews. Independent review does not determine whether required verification runs: Agents run checks and provide evidence for the affected scope on small direct fixes too. `rules/testing.md` sets verification principles; the project's design and rules specify what to run. Record completion, archive Plans, and clean up only after verification on the integrated commit passes and the user explicitly authorizes closeout. Releases and deployments follow project procedures separately.
- Present-state DESIGN describes what is actually implemented. Use the owning skill to write designs and rules instead of copying templates or procedures. Parallel implementers stay within their assigned scope; the coordinator handles shared documents that cross it.
