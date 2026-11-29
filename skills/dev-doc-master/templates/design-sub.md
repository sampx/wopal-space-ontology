# DESIGN — <Topic or Module>

> **Status**: Draft | Proposed | Active
> **Updated**: YYYY-MM-DD
> **Parent**: `./DESIGN.md` — the main DESIGN this sub-document decomposes
> **Parent Architecture**: `<product-design-path or N/A>` — the product architecture DESIGN this project follows (or `N/A` if this IS a product sub-DESIGN)
> **Parent Product**: `<product-prd-path or N/A>` — the product PRD this follows

Choose the contract that matches the parent tier:
- **Product Sub-DESIGN** (decomposing a product main `DESIGN.md`): follows product-design rules (`references/design.md`). Allowed and expected to plan target product architecture, cross-project subsystem roles, and unbuilt capabilities before project implementation (verify any existing repo paths referenced).
- **Project / Module Sub-DESIGN** (decomposing a project main `DESIGN.md`): follows present-state rules (`references/design-project-guide.md`, typically `Status: Active`). Document only shipped, code-verified capabilities, active business rules, and full failure outcomes; explicitly label untested items with their verification condition and never write unbuilt plans as live behavior.

Aim for 300 lines or fewer. Past 500 lines the docset gate warns and you should look for content to relocate or condense; it never blocks.

---

## Overview and Scope

Write two short paragraphs, in plain language, for a reader who has never opened the code:

1. What this module solves, what a user can observe, and its single most important limit. Three to five sentences. No internal class names, no directory paths, no rule identifiers.
2. What this document owns and what it does not. Name the owner of anything you hand off and link to it. Do not restate the section list below — the headings already say it.

Skip the ownership paragraph only when the parent `DESIGN.md` has no sibling modules that could be confused with this one.

Code locations belong in the main `DESIGN.md` `## Module Architecture` map; do not repeat that path list here.

## Usage and Interface Contracts

How a caller, operator, or sibling module invokes this unit:

- Entry points, invocation patterns, key configuration switches, defaults, and explicit constraints or limits
- Behavioral contracts (actor, trigger preconditions, `must` / `may` / `must not`) with relative links to the owning source definitions

Do not transcribe full source directory trees, exhaustive CLI flag tables, or complete API field inventories.

## <Domain Concept or Core Mechanism 1..N>

Replace this placeholder with **1..N bespoke `##` headings**, each named after a real domain concept in this module (for example `## Request Routing Pipeline`, `## Scheduling State Machine`, `## Storage Codec`, or `## Extension Points` only if the module really exposes plugin or hook points).

Start each section with its conclusion in one sentence, then explain. A heading that reads `Domain Concept`, `Core Mechanism`, or `Details` means the section is not yet understood well enough to write.

Across these sections and the anchors below, cover all **5 Required Coverage Elements**:
1. **Actor & trigger preconditions**: who invokes each major path and under what state or input preconditions
2. **Component collaboration & ordered sequence**: step-by-step execution or ASCII flow/state diagram showing how internal parts interact
3. **Permissions, obligations & invariants**: explicit `must` / `may` / `must not` guarantees and branching rules
4. **Side effects & state writes**: durable files, database records, caches, or events mutated along the path
5. **Complete failure outcomes & recovery**: concrete error semantics, rollback versus persisted partial-failure residue, and operator or caller recovery steps

## Data and State Model

Durable or runtime state owned by this module. When the module holds no durable state, say so in one sentence instead of leaving an empty table.

| State | Location | Owner | Lifecycle & Rules |
|---|---|---|---|
| | | | |

## Business Rules and Failure Boundaries

Required on active Project Module Sub-DESIGNs: active business rules, quotas, invariants, feature flags or switches, error semantics, partial-failure residue versus rollback guarantees, recovery steps, and known limitations owned by this module. Never create a separate `BUSINESS_RULES.md`.

## References

Optional — omit the whole section when no external sources apply. Record only sources outside this project: external standards or specifications, upstream open-source projects, or cross-repo design documents.

| Document | Purpose |
|---|---|
| `<external-source>` | `<what this external specification, upstream repo, or cross-repo doc contributes>` |

Never list this project's own `DESIGN*.md`, `AGENTS.md`, `proposals/`, or source and test files here. Link a sibling document inline where the prose needs it.
