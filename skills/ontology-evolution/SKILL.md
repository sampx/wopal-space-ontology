---
name: ontology-evolution
description: >
  Observe, synthesize, maintain, and evolve ontology capabilities, and handle space/ontology synchronization, assembly, or upstream contribution. Use for reusable workflow corrections, recurring friction, or changes to ontology capability assets.
---

# ontology-evolution

Turn real work friction into reliable signals, mature signals into lasting capability, and land improvements safely.

The main flow is **observe → diagnose → route → synthesize → direct maintenance or Proposal delivery**. This file keeps only decisions and the main workflow; load references on demand for landing, command, and maintenance detail.

## Core contract

- Find the existing capability owner first and prefer repairing it; create a new capability only when no existing owner fits naturally.
- A proposal is not implementation authorization. Every proposal waits for explicit user approval before landing.
- The user decides Proposal approval, acceptance, and delivery; direct maintenance follows explicit authorization and applicable verification.
- Wopal orchestrates and records; Fae implements; a user-confirmed independent reviewer reviews; Maka observes, analyzes, and proposes.

## Roles

| Role | Owns | Does not own |
|------|------|--------------|
| **Maka** | Observe signals, accumulate evidence, synthesize mature issues, write proposals when requested | Write proposals during observation; edit capability assets; land changes |
| **Wopal** | Detect signals, keep the primary task moving, trigger synthesis; orchestrate landing after approval | Interrupt the primary task for Maka's intermediate analysis; implement in place of Fae |
| **Fae** | Modify capability assets in the assigned workspace and verify the implementation | Commit; edit proposals; advance stages |
| **Independent reviewer** | Review as confirmed by the user; Rook is one possible choice | Fix findings or accept on the user’s behalf |
| **User** | Confirm review arrangements, approve proposals, choose and perform acceptance, decide integration and delivery | — |

---

# Continuous session evolution

## What is worth observing

Treat an event as an evolution signal only when it may mean **a capability should behave differently the next time a similar situation occurs**. Typical sources:

- The user corrects an Agent's judgment, behavior, workflow, or communication.
- The same detour, bad assumption, or repeated work recurs.
- A tool / environment failure exposes a stable wrong assumption.
- A known lesson still has no stable capability owner.
- A new approach clearly outperforms the current one and is worth reusing.

An ordinary project bug, one-off network failure, or task-specific business fact is not automatically an evolution signal just because something went wrong.

## How Wopal collaborates with Maka

When the runtime supports sub-agent collaboration:

1. **Start on demand and reuse.** Prefer one Maka child thread per logical session.
2. **Send only necessary evidence.** Give the problem, user correction, key context, failure result, or effective pattern; do not copy the full parent history by default.
3. **Keep the primary task moving.** After sending a signal, Wopal continues the current work, does not wait for Maka, and does not surface intermediate analysis to the user.
4. **Synthesize at closeout.** When the main task is complete, the session is winding down, or the user explicitly asks for an evolution summary, Wopal asks Maka to `synthesize`.

If no usable sub-agent collaboration exists, Wopal may perform the same synthesis once at closeout; do not add persistence machinery merely to imitate a background Maka.

## Maka's observation and synthesis modes

### Observation

Maka only diagnoses, classifies, and accumulates evidence; it does not create proposals:

| State | Meaning |
|-------|---------|
| `discard` | One-off, already covered correctly, or not reusable |
| `local` | Valuable, but only for the current project / space |
| `candidate` | May need a capability change, but evidence or ownership is not stable yet |
| `mature` | Evidence is strong enough to consider a capability change during synthesis |

`mature` does not mean “write a proposal now.” Observation exists to reduce noise, merge duplicates, and strengthen evidence.

### Synthesis

Only when Wopal explicitly requests `synthesize`, Maka:

1. Merges same-root / duplicate signals and drops weak evidence or issues already covered by existing capability.
2. Generalizes mature signals and checks for local or sensitive-detail contamination.
3. Finds the capability owner before deciding whether to repair or create capability.
4. Decides whether the change fits direct maintenance or needs a formal proposal, and gives that recommendation to the user; **never creates a proposal without explicit user confirmation**. Zero proposals is a valid result.

## Capability routing

| Problem essence | Preferred owner |
|-----------------|-----------------|
| An Agent's role, responsibilities, decision principles, or long-lived default behavior is wrong | Agent prompt |
| A behavior constraint applies only in a matching scenario | Rule |
| The problem is how work is performed: workflow, steps, verification, or tool use | Skill |
| A fixed human-to-Agent work entry or instruction contract needs to change | Command |
| A real tool, runtime state, automation, or system integration is missing | Plugin / runtime owner |
| The capability is fine, but a space type should or should not receive it | Assembly / archetype |
| The knowledge is specific to the current project or space | Project `AGENTS.md` / space memory |

When ownership overlaps, the boundary is unclear, or a formal proposal is about to be written, read [`references/capability-routing.md`](references/capability-routing.md). Read the relevant DESIGN only when the issue challenges the capability model, loading lifecycle, or architectural ownership.

---

# Writing an evolution proposal

The point of a proposal is not to archive what happened; it is to make the same kind of situation go better next time.

## Decide whether a proposal is needed first

Apply the same test as for ordinary projects: whether a design decision must be added, changed, or overturned, not change size, asset type, or development stage. The ontology does not use Issues.

- Fixes, optimizations, and instruction maintenance within settled design proceed under explicit user authorization, with verification and affected document synchronization. No Proposal, Plan, or Flow Graph is needed; honor any separately arranged review. Prepare the workspace under the ontology Git guidance; explicitly authorized bounded maintenance may use the registered branch.
- For a design change, use `df-proposal` to settle and record the target design, deliver the approved change, then synchronize present-state DESIGN. Investigate unclear design boundaries first; observation does not automatically create a Proposal. Synchronization, assembly, and contribution retain their own authorization.

## Generalize first

- Remove absolute paths, project / product / customer names, session ids, timestamps, commit hashes, and other local detail.
- Keep evidence and constraints that actually determine capability behavior.
- Test: a reader who has never seen this space can still understand and apply the change.

## Decide content ownership and assembly scope separately

First decide where the content itself belongs:

- Facts, preferences, or lessons that only belong to the current project / space → project `AGENTS.md` or Space memory.
- Formal Agent / Skill / Rule / Command / Plugin content that should be retained and reused → the Ontology capability pool.

Untracked capability files are only a transient working-tree state. Once a complete capability is meant to be kept, widen the sparse range safely and commit it to the registered Space branch.

Then decide how a formal capability is assembled:

- **Type-default assembly**: add it to `assembly/archetypes/<type>.yaml`; spaces of that type get it by default.
- **Space-local assembly**: the type does not include it, but this space needs it → `space-meta.include`.
- **Space-local exclusion**: the type includes it, but this space does not want it → `space-meta.exclude`.

Entering the capability pool does not imply that a capability must enter a type archetype. Assembly scope is a separate decision.

## Write it

After explicit confirmation to write a Proposal, load `df-proposal` and use its unified template in the ontology repository's `docs/proposals/`. Cover capability ownership and Assembly Intent where relevant; use no separate template or implementation stage. Query the new format through `wopal space proposal list/view` without needing a Flow Node; read legacy records in place and preserve frozen archives. Use `dev-flow` to confirm with the user whether to review the proposal and who will review it. Implement only after user approval.

# Landing an approved proposal

The controller uses the `dev-flow` public delivery SOP for implementation organization, Flow Graph recording, independent review, and user acceptance; the approved Proposal's `Delivery` selects Direct or Plan. This skill owns the ontology-specific Git and assembly guidance, not a separate lifecycle. The controller coordinates approved implementation; if delegated, Fae does not commit, edit Proposals, or write Flow Graph/acceptance records. Synchronization and contribution are authorized separately.

Before ontology Git writes, read [Ontology Git Operations](references/ontology-git.md); use `scripts/ontology-worktree.sh` only for creation or reuse.

# Maintaining ontology and space capabilities

This skill also owns the maintenance entrypoint for ontology / space status, synchronization, capability assembly, and upstream contribution.

- For `space status/sync`, `ontology status/sync`, capability add/remove, or untracked-path protection, read [`references/maintenance.md`](references/maintenance.md).
- Before creating, revising, retrying, or closing an upstream PR, also read [`references/contribution.md`](references/contribution.md).
- Synchronization authorization does not authorize PR publication, merge, or deletion; each remains a separate user decision.
- A merged contribution with a retained contribution worktree or branch is unfinished closeout work: surface the residue in the same interaction and obtain the user's cleanup decision before concluding. If the current instruction already authorizes cleanup for that PR, proceed without asking again; ordinary sync still never implies deletion.

---

# Boundaries

- **Maka writes proposals only.** Its write scope is `docs/proposals/proposed/`; it never edits capability assets.
- **Wopal orchestrates, Fae implements when delegated, and the user confirms review arrangements.** Nothing uploads or publishes automatically.
- `/wopal:evolve` and `/wopal:distill` belong to the memory-evolution loop; if distilled memory calls for ontology change, it still enters this workflow.
- `wopal/ontology-maintain` is only a thin trigger for this skill; it does not define another protocol.
- Implement capabilities in the assembled `.wopal` worktree or derived isolation; upstream publication uses a separate contribution worktree.

# References

- Capability ownership and routing boundaries: `references/capability-routing.md`
- Ontology / space maintenance: `references/maintenance.md`
- Upstream PR creation, revision, and closeout: `references/contribution.md`
- Assembly / sparse-isolation background: `docs/DESIGN-distribution.md`
