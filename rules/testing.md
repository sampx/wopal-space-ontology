---
trigger: model_decision
description: Follow this rule when establishing or adjusting project verification mechanisms, and when designing, writing, changing, reviewing, or debugging tests and quality gates.
keywords:
  - 'test'
  - 'testing'
  - 'verification'
  - 'quality gate'
  - 'unit test'
  - 'integration test'
  - 'e2e'
  - 'system test'
  - 'contract test'
  - 'ci'
  - 'flaky'
  - 'race'
  - 'timeout'
  - '测试'
  - '验证'
  - '质量门禁'
  - '单元测试'
  - '集成测试'
---

# Testing and Verification Best Practices

## Goal

- The primary value of testing and verification is to **reliably distinguish correct behavior from incorrect behavior**: bad code should reliably fail and good code should reliably pass.
- The same code, inputs, and controlled environment should produce the same result repeatedly; ordering, machine load, or unrelated tests must not change the conclusion.
- **Lowest-cost sufficient proof**: every gate and test must name the specific regression it prevents, its observable result, and why existing lower-cost checks are insufficient; cases, repeated runs, and evidence rituals without independent proof value do not enter routine gates.
- **Verify how the product uses dependencies, not the dependencies themselves**: prefer controlled doubles when proving product reads/writes, error handling, or rollback; use exclusive test resources for targeted compatibility checks only when compatibility with real dependencies, systems, or environments is itself a delivery commitment.
- **Routine acceptance inspects only the current delivery**: check affected scope and sensitive data across the baseline-to-candidate diff; whole-repo history scans or audits of pre-existing environments are targeted audits run only for an explicit goal, never prerequisites for daily verification or cross-environment transfer.
- **The space sets principles; projects decide practices**: tools, commands, versions, runtime environments, and concrete test cases are chosen by each project according to risk; never encode project- or stack-specific exceptions in this rule.
- Test speed is a quality attribute: give developers local, fast feedback first, then widen verification according to risk.

## Test Value

- Every test must protect a clear observable behavior, protocol, or invariant. If you cannot explain what broken implementation would make it fail, redesign the test.
- Assert outcomes, state, protocols, or effects rather than private implementation details, call counts, or internal structure unless those details are themselves part of the public contract.
- A success-path test must prove output or final state, not merely that no exception was thrown. Trigger failure paths explicitly and assert the specific error, preserved state, and cleanup result.
- Apply fault-injection / mutation thinking to important logic: deliberately introducing the target defect should make existing tests fail reliably. Coverage percentage is not a substitute for that proof.
- Use red → green → refactor when all three are true: the change adds, fixes, or intentionally changes observable behavior; that behavior can be expressed as an automated assertion before implementation; and the test will remain useful regression protection after delivery.
- TDD is a behavior-design tool, not a mandatory RED ceremony for every code edit. Pure behavior-preserving refactors, removal of obsolete internals, move/rename/import cleanup, config/build/CI/metadata/dependency changes, presentation-only layout/style work, exploratory work, and glue better proved by integration/smoke verification may skip a RED cycle, but still require risk-appropriate evidence.
- When removing behavior or code, remove tests whose only purpose was to assert the deleted behavior and keep or update tests that protect surviving contracts. If the removal creates a new observable behavior (for example, an old command must now be rejected), test that behavior; never test merely that source code disappeared.
- Pure refactors keep existing behavior and regression tests green. If the legacy area lacks a safety net, add characterization/regression coverage for current behavior before refactoring; do not manufacture a fake RED for unchanged behavior.
- Do not stack multiple tests that prove the same behavior only through different implementation paths. Consolidate same-shaped input/output cases with a data-driven or parameterized form when practical.

- **Accumulate reusable verification**: protect durable business contracts and important regression risks with repeatable project tests; reuse, update, or add the relevant scenarios and maintain their executable entry points and applicable scoped selection mappings in the feature delivery. Real-environment contracts that routine tests cannot prove may be retained as separately invoked targeted cases, without requiring routine CI. Do not require permanent cases for one-off diagnostics, exploration, environment checks, or human-only acceptance; do not duplicate sufficient existing coverage. Temporary scripts may support exploration, but a passing run log cannot replace required durable cases. Version test sources and necessary fixtures in the owning project; keep per-run evidence in isolated temporary locations.

## Lowest-Cost Sufficient Layer

- Choose the lowest-cost layer that provides sufficient evidence for **the boundary that must be proved**; do not enforce fixed percentages or specific tools across layers. Layers with no corresponding capability or risk may be marked inapplicable rather than forcing filler tests.
- **L0 Static gates**: verify that source code, configuration, dependencies, or changes satisfy required constraints without starting the product; prioritize affected scope.
- **L1 Unit tests**: verify isolated logic or the behavior of a single component without depending on real collaboration between components. Cheap, stable in-process dependencies may stay real.
- **L2 Integration tests**: verify actual collaboration between components or actual interaction across boundaries such as processes, filesystems, and databases; keep the tested boundary real and replace other dependencies as needed.
- **L3 End-to-end tests**: verify a complete core user journey from a public product delivery entry point to an observable final outcome using isolated local resources or controlled external services. Introduce real entry points only for high-value primary journeys that lower layers cannot sufficiently prove; verify actual state changes for stateful operations, verify state preservation on cancellation, rejection, or conflict, and do not promote auxiliary pages or low-risk branches wholesale into E2E.
- **L4 Targeted checks and manual acceptance**: verify real-environment compatibility and human experience tied to delivery commitments; schedule separately for explicit goals and risks while preserving user authorization.
- A contract is a verification objective, not a separate layer: a unit test can check serialized output, while an integration test can check a cross-process protocol. Runtime, host requirements, network access, and inclusion in a release gate do not determine the layer. Do not escalate to real networks, real processes, or a full system merely for realism when a lower layer can prove the behavior reliably.
- When a high-layer test discovers a defect that can be reproduced reliably at a lower layer, add the lower-layer regression test instead of keeping only the expensive reproduction.
- A release gate proves that a release candidate is safe to ship. It should not unconditionally repeat the complete nightly/full CI suite. If a product requires Full CI as a release prerequisite, prefer reusing a trustworthy result for the exact same SHA rather than recomputing the same expensive suite.
- **Heavy E2E proves core business outcomes, not surface details**: browser and end-to-end layers are not general UI-regression tools. Do not add or expand E2E/browser cases or scenarios for presentation-only logic, element visibility or layout, wording, copy, styling, animation, timing, or output style, nor for low-risk auxiliary branches; these are covered by cheaper unit, script, or component tests when useful, or explicitly reported as not covered and judged by review and human acceptance. Add a heavy case only when it proves a core user journey or state transition that lower layers cannot. A small surface change must not thicken the heavy suite; attaching display assertions to existing E2E cases is equally prohibited. This is a shared floor for every project in the space: a project verification design may add stricter local rules, but must not loosen this boundary.

## Project Verification Mechanisms and Localization Boundaries

- **One clear entry point, scoped by impact**: each project should specify how to inspect verification scope, check changes, run relevant cases, and execute the project full suite (registered routine automated checks, excluding targeted audits or manual acceptance). Select checks by the contracts a change affects and merge shared checks; widen scope only when shared foundations change or boundaries cannot be isolated; assign executable examples and samples to their actual contracts.
- **Project verification design as the daily entry point**: each project maintains one verification sub-design (linked from the main DESIGN, named by project convention) covering entry points, scoped selection mapping, isolation methods, evidence requirements, and uncovered boundaries, as well as how feature changes determine outcomes to prove, add regressions, register scoped mappings, and confirm actual execution.
- **Localize first, deduplicate second**: calibrate against this rule when establishing or adjusting a project verification mechanism. Once a project has executable entry points, test-addition guidance, and inspectable evidence, daily implementation and verification use the project design as entry point, and project rules only point to local practices and retain necessary constraints without restating this rule or tool inventories. Projects without a local verification design continue verifying directly against this rule; each project cleans up redundant references as it adopts its own design.

## Determinism and Isolation

- Unit/Contract tests should not secretly depend on a real network, wall clock, user HOME, current cwd, undeclared environment variables, fixed ports, shared temporary directories, random ordering, or machine-global caches.
- Inject, freeze, fake, or isolate such dependencies. When real semantics are the subject under test, move the test to the layer that owns that resource.
- Never use a host-environment substring that can legitimately appear in product output as a negative assertion: for example `os.homedir()` may prefix the product's own install or checkout path on some machines. Isolation assertions must target the specific value that proves leakage (the host's default config/home path) and hold regardless of where the checkout lives.
- Each test owns only the resources it creates and cleans them up on success, failure, cancellation, and exceptional paths. Never delete or reuse state owned by another test.
- **Never touch live production or user environments**: automated tests must not read, write, restart, or mutate production data, user home/config/credential stores, or running user services; every integration or subprocess test must explicitly redirect home, config, and state paths into a test-owned temporary directory instead of relying on inherited defaults.
- **Zero subprocess or daemon residue**: tests that spawn real subprocesses, background daemons, or containers must isolate them in dedicated process groups or managed lifecycle scopes, provide a test-owned fallback kill path independent of the shutdown command under test (never silently discarding cleanup errors), and verify at teardown that child processes have exited so leaks fail the test loudly rather than lingering on the host.
- Any process-global/runtime-global mutation such as env, cwd, locale, global mocks, or singleton caches needs a clear owner and must restore the exact pre-test state.
- Tests must not depend on data left by another test. Running alone, in a different order, or in a related combination should preserve semantics.
- Concurrency is allowed only for genuinely independent tests. Shared process globals, ports, paths, database records, mock registries, or lifecycle resources are not independent by assumption.

## Test Doubles and Boundaries

- Do not define "Unit" as "mock every dependency". Stable, cheap, in-process collaborators are often more valuable when kept real.
- Put test doubles at explicit external-system, transport, time, randomness, or high-cost boundaries, or where a test must isolate side effects it does not own.
- Prefer dependency injection, services/factories/layers, or explicit seams over process-wide monkey patches or module replacement that can leak across tests.
- Use contract tests for cross-module or cross-process protocols so both sides agree on the same facts instead of mocking incompatible worlds independently.
- **Independence of test doubles and expected results**: derive simulated behavior and expected results from independent contracts, samples, or observable outcomes; do not reuse the logic under test to generate either, so the same defect cannot cancel itself out between the implementation and its double.
- **Fidelity boundaries of test doubles**: faithfully simulate the external contracts and relevant failures needed for the current verification, rather than reproducing the external system for completeness. When compatibility with the real external system must be proved, perform targeted verification separately; passing tests with doubles is not evidence of that compatibility.

## Async and Time

- Synchronize on **events, state, or completion signals produced by the operation under test**, never on a fixed sleep/delay that guesses readiness.
- Timeouts are failure backstops and deadlock protection, not readiness mechanisms. Increasing a timeout alone is never a flaky-test fix.
- For one-shot readiness, completion, or shutdown, expose an observable Promise/Future/Deferred/Latch/callback. Poll only genuinely published state and always use a defined termination condition.
- When using a fake clock, advance and restore it explicitly. Use real time only in a higher-layer test whose purpose is to verify timing or scheduling semantics.

## Flaky-Test Policy

- A flaky test is a defect, not acceptable CI noise. Classify the root cause: product race, test pollution, resource lifecycle, incorrect synchronization, ordering dependency, real external dependency, or environmental assumption.
- A fix must explain the root cause and remove the trigger. One successful rerun is not evidence.
- **Never** make flaky tests green by retry/until-green, merely increasing a timeout, weakening/removing assertions, shortening an observation window, fixed sleeps, modifying the implementation under test or substituting tested results, or serializing the entire test suite.
- A test that inherently owns a shared resource may constrain concurrency at that test or fixture boundary; do not serialize the whole suite to hide ownership problems.
- Verify a flaky fix against the original failure scenario, independent cold processes, and relevant combined/order-sensitive execution. Any failed run means the issue remains unresolved.
- If the full suite still fails, inspect the failing evidence and reclassify it; do not loop until a green run appears.

## Performance and Verification Cost

- Run the smallest scope that can answer the current question: target test → owning module/package → related combination/integration → full suite.
- Do not repeatedly run expensive System/E2E checks after every small edit; widen verification when the risk boundary changes or the work is approaching delivery.
- Projects should maintain an explainable baseline or budget for important test entry points. Material regressions require explanation and removal of unnecessary real I/O, repeated setup, or duplicated suites.
- Concurrency is a cost optimization for independent tests, not a correctness prerequisite. Achieve isolation first, then parallelize.
- CI should surface failures early and locally. Nightly/full CI owns whole-repository health scanning; release gates own release-candidate-specific risk. Do not duplicate the same work across gates without an explicit requirement.

## External Systems and Shared Assets

- Real external accounts, repositories, services, or fixed topologies that must persist should be controlled read-only test assets; do not destroy or rebuild shared assets for a single run.
- Temporary branches, files, data, containers, processes, listeners, and sockets created by a test remain that test's responsibility and must leave no cross-run residue.
- Never put real credentials or production data into fixtures, logs, assertion output, diagnostics, or uploaded artifacts. Distinguish product failures from environment failures and test-infrastructure failures.

## Delivery Evidence and Verification

- **Status semantics**: `PASS` (required checks ran completely on the right candidate with expected results), `FAIL` (assertion, coverage, privacy, or completeness check failed; zero-case runs, omitted checks, unregistered skips, or partial runs never count as passing), `BLOCKED` (missing required tools or external conditions prevented execution; never counts as passing), `N/A` (objectively inapplicable, with stated reason).
- **Inspectable evidence**: the implementer provides verifiable candidate identity, relevant baseline, runtime environment, actual results, and a `Not Verified` list. When selecting cases dynamically, verify that expected cases actually ran; cross-environment transfers carry only what verification needs and must prove execution matches the candidate.
- **Result reuse and re-verification**: do not rerun trustworthy results for the same candidate under the same environment conditions; re-evaluate or re-verify affected scope when evidence is missing or stale, gates themselves changed, omissions or suspect assertions are found, or the candidate or execution conditions change. Technical passes never substitute for user acceptance, integration, or release authorization.
- **Integration gate**: after a delivery is integrated into its integration branch (a local merge or squash delivery to `main`), the project's full local verification suite must run and pass on the integration commit before the delivery may be recorded as verified or completed, archived, or released. A failing suite blocks closure. When hosted CI is not triggered on push (for example to preserve quota), the integration gate is local and cannot be delegated to a later push-triggered or release-triggered run; the release path must not be the first place a failure is discovered.

## Review Checklist

Before delivering a test- or verification-related change, answer at least:

1. What observable behavior, protocol, or invariant does this test or gate protect, and why are existing lower-cost checks insufficient?
2. What implementation defect makes it fail reliably?
3. Is this the lowest-cost layer that can prove the behavior?
4. Does it depend on undeclared time, network, environment, paths, global state, or ordering?
5. Does async synchronization use events/state rather than elapsed time?
6. Does every resource, subprocess, and process-global mutation have an explicit owner, an independent fallback cleanup with zero-residue verification on exceptional paths, and strict isolation from live production and user environments?
7. Is concurrency limited to genuinely independent state?
8. Does a flaky fix have root-cause evidence rather than retry/timeout/weaker assertions/substituted results/global serialization?
9. Does verification widen from cheaper to more expensive scopes, select checks by impact, and verify expected cases actually ran (no zero-case runs or missed shared contracts)?
10. Is the cost of the new test or gate proportionate to the risk it proves, and does delivery evidence accurately match the candidate and baseline?
