# Proposal practices by domain

Select relevant domains for the actual change; combine them when needed. This table defines minimum applicable contracts for investigation and target specification, not a mandatory outline. Specify applicable new or changed aspects; omit irrelevant ones. Project-specific standards and higher-level design take precedence; general requirements are in specification.md.

| Proposal domain | Required applicable contracts |
|---|---|
| Product feature | Users, goals, end-to-end scenarios, feature boundaries, business rules, defaults, failure feedback, and observable outcomes |
| UI / UX | Information architecture, page or component ownership, interaction and navigation, loading/empty/error/success states, accessibility, responsiveness, and existing design system where applicable |
| Backend service | Module responsibilities and dependencies, call/data flow, inter-module signatures and input/output semantics, state owners, concurrency and consistency, authorization, failures and observable behavior |
| API / SDK | Callers, endpoint/method or public signature, request/response fields and types, required/default values, authentication/authorization, status/error codes and semantics, lifecycle, retry/idempotency, compatibility and versioning as applicable |
| CLI | Command purpose, arguments and defaults, input sources, output and exit codes, state side effects, noninteractive behavior, failure and recovery |
| Architecture refactor | Current and target responsibilities and dependencies, key collaboration, migration boundaries, preserved behavior and contracts, replacement cleanup, and transition risks |
| Data and storage | Entity/field names, types and semantics, relationships and ownership, uniqueness and invariants, reads/writes and transactions, concurrency, retention/deletion, migration, recovery and consistency |
| Configuration | Keys, shape, types, defaults, valid values, sources and precedence, effective timing, validation failures, compatibility and migration |
| Workflow | Roles and permissions, inputs/outputs, states and transition conditions, step order, approval ownership, failure/interruption/reentry, and recovery |
| Testing | Behaviors and risks to prove, verification boundaries, test layers, environment/data isolation, quality gates, and failure diagnosis |
| Agent or automation capability (within a project) | Triggers, responsibilities and authority, inputs/outputs, decision rules, tools and state, failures and recovery, verification scenarios |

Choose details that materially affect behavior or architecture. For example, CLI design defines error exits and failure state, not just command names; UI design defines feedback after actions, not just pages; refactoring defines preserved behavior and ownership transfer, not just a module diagram. Use concrete scenarios and inspectable constraints to remove ambiguity without designing hypothetical future extensions.
