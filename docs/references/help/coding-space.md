# How This Space Works — Coding Type

This file covers usage specific to coding-type spaces. It builds on the common reference; only delta is listed.

---

## What This Space Is Optimized For

This space is tuned for software development. The primary working directory is `projects/`, where code repos live. Most tasks will involve reading, writing, reviewing, or managing code.

---

## Coding Workflow

Day-to-day work follows one unified `dev-flow` entry, routed by where the work is authorized:

- **Direct** — work inside settled design with your explicit authorization, or an approved Proposal whose `Delivery` is `direct`. No Plan/Task is created.
- **Plan** — an approved Proposal whose `Delivery` is `plan`, or an ordinary-project Issue you explicitly choose to handle with a Plan. Tasks and `- [ ] Done` checkboxes live in the Plan document itself. You approve the implementation arrangement; Plan status is `proposed / approved / done`, and Graph tracks delivery progress.
- **Proposal** — a new, adjusted, or overturned design decision. An Issue cannot authorize a design change.
- **Issue** — records a defect or task inside settled design in the target project's own GitHub repository; the ontology uses no Issues.

Delivery progress for work started from a Proposal or a Plan is tracked in the Flow Graph: each node records its target branch, workspace, implementation review result, user acceptance, and formal delivery. The coordinator commits Graph and Plan records at key milestones, preserving the complete delivery before removing a completed node. Small fixes and Issue fixes the user assigns directly do not need these delivery nodes.

- **Approved Proposal and Plan deliveries require independent implementation review and verification**; pre-work review and the reviewer are agreed with you
- **Immediate improvements, small fixes and project Issues directly assigned for implementation** can be handled without review; the affected checks still apply
- **Simple changes** inside settled design can go Direct once you explicitly authorize them
- Complexity or parallelism alone does not create a Plan

You don't need to learn the full pipeline. Just tell me what needs to be done and I'll route it.

---

## Project-Level Rules

Each project in `projects/` may have its own `AGENTS.md` file, defining project-specific conventions:

- Language and framework conventions
- Testing requirements
- Commit style guidance
- Agent behavior specific to that project

**Always check the project's `AGENTS.md` before starting work there.** Space-level rules are the baseline; project-level rules are more specific and override when they conflict.

---

## Coding-Specific Commands and Skills

| Command/Skill | Why It Matters Here |
|---------------|-------------------|
| `dev-flow` | The unified entry for Direct, Proposal, Issue, and Plan work: routing, Plan/Issue authoring, and the public delivery SOP; loads automatically |
| `df-implement` | Implementation quality for the implementer — code, tests, present-state DESIGN, and rules sync |
| `df-implement-review` | Independent implementation review and verification of a completed delivery |
| `agents-collab` | Sub-agent delegation protocol (Wopal→Fae→Rook) |
| `/review` | Used more frequently — all non-trivial code goes through review |
| `/commit` | Ensures commit messages follow the space's format |

**How delegation works for coding tasks:**

1. Wopal checks the authorization source and routes the work through `dev-flow` (Direct or Plan), recording the delivery node in the Flow Graph
2. Fae implements, tests, and syncs documentation and rules under `df-implement`
3. Once implementation and checks are ready, Wopal reports the candidate version and evidence and asks you to confirm the independent reviewer (Rook is one option) under `df-implement-review` (aiming to converge in two rounds)
4. Issues found → Fae reworks → re-review proceeds as confirmed with you
5. Review passes → you accept the delivery → Wopal completes the formal delivery and closeout

You don't need to manage this process. Just tell me what needs to be done.
