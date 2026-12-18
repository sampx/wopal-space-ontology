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

For a feature, bug, refactor, proposal, Plan, or delivery request, the coordinator starts with `dev-flow` and identifies the right step. A design change goes through a proposal. Regular projects can work within settled design under explicit authorization; ontology bugs and capability changes start with an ontology proposal. A requested improvement, small fix or direct implementation of a project Issue within settled design does not need independent implementation review. The coordinator confirms who reviews whenever a review is arranged and carries out the applicable verification and closeout. Each specialist carries out the assigned part.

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

- The proposal records the design and the two review fields; the Plan records approval to start, the two review fields, and the tasks. On Proposal- or Plan-driven deliveries, independent implementation review and verification are required; only pre-implementation `Review` may be explicitly user-authorized `SKIPPED`. New drafts and approved documents awaiting verification start both fields as `PENDING`; record the real review verdict and final stage outcome. Neither document duplicates workspace or implementation progress.
- Flow Graph records authorized deliveries: waiting to start, implementing, validating, or closed. Unapproved proposals and Plans stay out. Regular-project Issues belong to the project's own GitHub repository. Ontology work does not start from an Issue.
- The user decides approval, acceptance, integration, and closeout, and confirms whether to review and who reviews. Independent review does not determine whether required verification runs: Agents run checks and provide evidence for the affected scope on small direct fixes too. `rules/testing.md` sets verification principles; the project's design and rules specify what to run. Record completion, archive Plans, and clean up only after verification on the integrated commit passes and the user explicitly authorizes closeout. Releases and deployments follow project procedures separately.
- Present-state DESIGN describes what is actually implemented. Use the owning skill to write designs and rules instead of copying templates or procedures. Parallel implementers stay within their assigned scope; the coordinator handles shared documents that cross it.
