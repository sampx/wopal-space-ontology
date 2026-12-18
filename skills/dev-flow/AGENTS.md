---
name: dev-flow AGENT RULES
description: Local rules for the development workflow and Plan validation
maintenance: Keep only durable constraints unique to this directory. Maintaining this file must follow the agent-rules maintenance specification in space-master.
---

# Agent Rules — dev-flow

Inherits the [ontology rules](../../AGENTS.md).

## Scope and Owning Design

- This directory owns the development workflow, operating references, Plan template, and document validator. See the [owning design](../../docs/DESIGN-coding-workflow.md).

## Local Constraints and Traps

- `verify-plan.py` reads one Plan. It does not query Flow Graph, call the CLI, write files, or advance state. A valid document does not prove approval or task completion.
- Python validation and SDK queries interpret shared fields consistently. Document-only quality checks stay in the skill; queries are not a second quality gate.

## Local Verification

- When adding or modifying tests in this module, assert observable results or errors against a specific contract; derive expected values from independently determined inputs and outcomes, never from another implementation under test or by using it as an oracle. Choose the lowest-cost sufficient boundary: call functions directly, and start a subprocess only when testing the CLI argument, exit-code, or output contract. Routine unit tests must not depend on a host-installed Wopal CLI, a Git repository, space registration, or any other live environment; when verifying a real boundary is required, use controlled test fixtures and an isolated environment.
- When changing the Plan validator, run `python3 -m pytest skills/dev-flow/tests/python/ -v` and check both accepted and rejected examples. Check the owning design when the validation boundary changes.

## User-Supplied Rules

(None)
