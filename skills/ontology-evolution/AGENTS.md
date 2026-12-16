---
name: ontology-evolution
description: Ontology capability evolution — continuous observation, synthesis, proposals, and landing and sparse Git safety
maintenance: Maintain only when a long-lived constraint appears that neither code, tests, nor DESIGN can carry. Record only rules that change future agent decisions; never one-off tasks, implementation facts, or anything derivable from the code. Every change must also update AGENTS.zh-CN.md with identical headings and the same rules.
---

# Agent Development Rules

## Canonical References

- Parent rules: `.wopal/AGENTS.md`
- Present-state design: `docs/DESIGN-evolution.md`
- Operation guidance: `references/ontology-git.md`

## Implementation Rules

`dev-flow` owns public delivery and `df-proposal` owns Proposals. Do not introduce another state machine or progress store in this skill. `scripts/ontology-worktree.sh` only creates/remounts and verifies a worktree; tests must exercise real isolation, reuse, and partial failures in temporary Git repositories, never in live spaces. Synchronization, contribution, and deletion each require user authorization.

## User-Supplied Rules

(None)
