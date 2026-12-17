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

- When changing the Plan validator, run `python3 -m pytest skills/dev-flow/tests/python/ -v` and check both accepted and rejected examples. Check the owning design when the validation boundary changes.

## User-Supplied Rules

(None)
