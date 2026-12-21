---
name: wopal-plugin Agent Rules
description: Module rules for the Wopal ellamaka runtime plugin — logging, path resolution, module boundaries, session model discipline, and module-local gates.
maintenance: Maintain only when a long-lived constraint appears that neither code, tests, nor DESIGN can carry. Record only rules that change future agent decisions; never one-off tasks, implementation facts, or anything derivable from the code. Every change must also update AGENTS.zh-CN.md with identical headings and the same rules.
---

# Agent Rules — wopal-plugin

## Scope and Owning Design

Wopal's dedicated ellamaka runtime plugin — rule injection, task delegation, memory system, context management.

Canonical references:

- PRD: `../../../docs/products/wopal-space/PRD.md`
- DESIGN: `.wopal/docs/DESIGN-wopal-plugin.md`
- Parent Rules: `.wopal/AGENTS.md`

## Architecture and Directories

| Module | Responsibility | Disable Switch |
|--------|---------------|----------------|
| Global (`index.ts`) | Load .env, consume engine-delivered config, register Hooks/Tools | None |
| Rules (`rules/`) | Rule discovery → condition matching → user message injection | `pluginConfig["wopal-plugin"].rules.enabled` — opt-in, default `false` |
| Memory (`memory/`) | LanceDB storage, semantic retrieval, memory injection | `pluginConfig["wopal-plugin"].memory.enabled` (master), `.memory.injection` (injection only) |
| Task (`tasks/`) | Non-blocking sub-sessions, state monitoring, bidirectional communication, concurrency control | None |
| Monitor (`monitor/`) | Periodic scheduling engine, unified strategy management | None |
| Context (`hooks/`, `context/`) | Session compaction and recovery, title generation, distillation | `pluginConfig["wopal-plugin"].context.enabled` — gates title/recovery/distillation; compaction always on |

| Directory | Responsibility |
|-----------|---------------|
| `src/hooks/` | Hook registration and injection logic; `system-transform.ts` is the sole system prompt modification entry |
| `src/tasks/` | Task management; `SimpleTaskManager` is the sole public entry |
| `src/memory/` | Memory persistence; `MemoryStore` (`store.ts`) is the sole persistence access entry |
| `src/monitor/` | `MonitorEngine` is the sole periodic scheduling engine |
| `src/tools/` | Plugin tool definitions; task tools use unified `wopal-task-*` prefix |
| `src/lifecycle/` | Generic process cleanup registry |
| `src/rules/` | Rule discovery, matching, formatting |
| `scripts/` | CLI tools, migrations, validation utilities |

Deployment: declared in `config/settings.jsonc` as the relative path `../plugins/wopal-plugin/src/index.ts`.

## Development Commands

| Scenario | Command |
|----------|---------|
| Install dependencies | `bun install` |
| Type check / auto-fix | `bun run typecheck` / `bun run typecheck:fix` |
| Tests / watch | `bun run test:run` / `bun run test` |
| Build | `bun run build` |
| Lint / format | `bun run lint` / `bun run format` |

Post-change order: `typecheck:fix` -> `typecheck` -> `test:run`. `typecheck:fix` leftovers must be fixed by hand, never skipped. `build` is for artifact verification only, not routine validation.

## Quality Gates

| Gate | Command | Blocks work when |
|---|---|---|
| Type check | `bun run typecheck` | any type error |
| Tests | `bun run test:run` | any test fails |
| Headless boot | `ellamaka run "reply with exactly: OK" --print-logs --log-level DEBUG` from the space root | a `Plugin initialized` marker is missing, or a new warning/error appears in `.wopal-space/logs/wopal-plugin.log` |

`bun run lint` and `bun run format:check` are informational, not gates: the lint script passes a `scripts` glob the ESLint config does not cover, and Prettier reports style issues this module has not cleared. Do not treat their non-zero exit as a new blocker, and do not widen config to silence them in an unrelated change.

Unit tests cannot cover bootstrap, config loading from real files, resource construction, or tool registration; the headless run above is their verification. Config-driven behavior uses isolated fixtures under `.wopal-space/.tmp/` (never the user's real `settings.local.jsonc`); `loadWopalConfig` accepts injected `pluginConfig` / `inlineOptions` / `fallbackEnvironment`. `WOPAL_HOME` overrides the config and storage root to make sandboxed runs possible.

## Local Constraints and Traps

### Logging

Use module-level loggers (`src/logger.ts`); `console.log` is forbidden.

| Logger | Scope |
|--------|-------|
| `coreLogger` | Bootstrap, lifecycle |
| `rulesLogger` | Rule discovery/matching/injection |
| `taskLogger` | Task delegation/monitoring/communication |
| `memoryLogger` | LanceDB/retrieval/injection |
| `contextLogger` | Session state/compaction/recovery/distillation |

- Log levels: trace(10) / debug(20) / info(30) / warn(40) / error(50) / fatal(60); default `info`
- **Log level usage rules**:
  - `info`: Core event completion — one info log per key event (e.g., distill done, confirm done, cancel). Do not add more
  - `debug`: Important data display — log key metrics/data points for operational visibility (e.g., message count, conversation length after extraction)
  - `trace`: Detailed debugging flow — step-by-step traces for troubleshooting (e.g., "already extracted", "too short, skip", "no memories extracted")
  - `warn`: Structured error output — must carry `{ err: error }`, never interpolate error.message
- Structured fields via `data` object, field names in snake_case; do not interpolate into message
- Error logs must carry `{ err: error }`; logging only `error.message` is forbidden
- sessionID format: `formatSessionID(sessionID, isTask)` → `<last10chars>(main|task)`
- Module-level loggers are process-wide singletons, but one process hosts several runtimes (one per space); their destination must NOT be frozen at import time — it follows the serving runtime
  - `createPluginRuntime` must call `bindLoggerRuntime(context, env, config)` while assembling a runtime; falling back to the process environment happens only when unbound
  - While bound, singleton call sites write to that runtime's `logDir`; unbound, they land in the global `<WOPAL_HOME>/logs` and a space instance logs to the wrong file
  - `src/logger-runtime-binding.test.ts` is the regression guard covering binding, fallback, and last-writer-wins routing

### Path Resolution

- `WOPAL_HOME` must be normalised through `resolveWopalHome()` (`src/paths.ts`) before it becomes a path; never feed it straight into `path.join`
  - the env value can be the literal, unexpanded `~/.wopal`; `join("~/.wopal", "logs")` yields a *relative* path that resolves against the process cwd and grows a junk `~/` directory inside the plugin package
  - normalisation expands a leading `~`, absolutises, and falls back to `<home>/.wopal` for empty values
- Test runs pin `WOPAL_HOME` to a temp directory (absolute) globally via `src/test-setup.ts`; a test that overrides it must restore that isolated value
- `src/test-isolation.test.ts` is the regression guard asserting writes land outside both the plugin cwd and the real `~/.wopal`

### Module Boundaries

- **tasks**: `SimpleTaskManager` periodic monitoring must register via `MonitorStrategy` into `MonitorEngine`
- **monitor**: New monitoring strategies implement `MonitorStrategy` and register with engine; creating independent scheduling chains in other modules is forbidden
- **memory**: `MemoryStore` is the sole persistence entry; records use `tags` field (not `concepts`)
- **context**: distillation follows `preview → confirm` two-step flow, skipping user review is forbidden

### Agent-Facing Tools

- `memory_manage`: pure memory operations — list/stats/search/add/update/delete/injected; registered when the memory store is available
- `context_manage`: session context — status/dump/compact, plus distillation actions distill/confirm/cancel; distillation requires the context capability (`context.enabled`)

### Target Session Execution Parameter Discipline

- For notifications, recovery or continuation in an existing session, route `promptAsync` to the target session ID and omit `agent`, `model` and `variant`; the Runtime resolves the target parameters at acceptance. Preserve existing parts, noReply and synthetic semantics.
- The first message of a new child task explicitly uses the delegated agent and existing tool restrictions; pass execution parameters only when explicitly choosing or changing them.
- Never copy execution parameters from the sender, historical event cache, initial task agent or an extra lookup. The cache is for display, context and token statistics, not execution selection.
- Call `summarize` after idle for the main session and immediately for child sessions, with body `{ auto: false }` and both providerID/modelID omitted. The Runtime resolves them; cached models may only be labelled as last observed.
- Both SDK calls use the outer `throwOnError: true`; preserve existing failure rollback and nonblocking task launch. HTTP 204 means acceptance, not task completion. Do not add blind retries or model fallback.

### Adding New Features

- **New hook**: Create file in `hooks/`, register in `hooks/index.ts` `createAllHooks()`
- **New tool**: Create file in `tools/`, register in `tools/index.ts` `createWopalTools()`; task tools use `wopal_task_*` prefix
- **New memory category**: Add in `memory/categories.ts`; identifier in English, importance 0-1
- **New monitoring strategy**: Implement `MonitorStrategy` interface, register with `MonitorEngine`
- **New environment variable**: `WOPAL_` prefix + `UPPER_SNAKE_CASE`; must sync to the debug switch table. Feature switches belong in config, not env
- **New config node**: Add to `src/config/schema.ts` with an explicit default (delivered via `pluginConfig["wopal-plugin"]`); document it in section 8
- **New HookContext field**: Must be optional (`?: boolean`) for backward compatibility. Default `true` for capability gates that preserve existing behavior; default must be `false` for opt-in switches (e.g. `rulesInjectionEnabled`)

### Naming Conventions

| Category | Convention | Example |
|----------|-----------|---------|
| Source files | `kebab-case.ts` | `idle-diagnostic.ts` |
| Test files | Same directory as source, `*.test.ts` | `task-launcher.test.ts` |
| Tool definitions | `wopal-task-*.ts` | `wopal-task-output.ts` |
| Hook functions | `create*` factory pattern | `createAllHooks()` |
| Loggers | Module-level singleton, import from `logger.ts` | `taskLogger`, `memoryLogger` |
| Environment variables | `WOPAL_` + `UPPER_SNAKE_CASE` | `WOPAL_PLUGIN_LOG_LEVEL` |

### Error Handling

- All async operations must try/catch; log with module logger at `error` level carrying `{ err: error }`, return safe fallback value
- Sub-session exceptions classified via `task-stop-classifier.ts`: `idle` / `stuck` / `error`
- LanceDB connection failure → degrade to empty Store; Embedding API failure → skip injection + warn log

### Type Safety

- Bare `as any` is forbidden; use type guards, `unknown` narrowing, or minimal interface definitions
- When SDK types are missing, add local declarations in `types.ts`; do not escape with `as any`
- `typecheck:fix` handles only mechanically fixable type issues; complex cases must be fixed manually
- Routine validation uses `bun run typecheck`; do not call `tsc` directly

### File Size

Source files ≤500 lines; split when exceeded. Split signals: >500 lines / function >50 lines / >2 responsibilities / >15 imports.

## Testing

- Plugin behavior changes that meet the canonical `rules/testing.md` TDD applicability criteria must use TDD; keep the failing assertion at the observable plugin boundary instead of testing private implementation structure.
- New modules must have `*.test.ts` covering main paths and edge cases
- Code style: TypeScript ESM, `.js` extension imports; Vitest framework, tests co-located with source

## Do Not

- Use `console.log` (use module-level loggers)
- Use npm / pnpm (Bun only) — the Bun toolchain is the single toolchain. No `pnpm-lock.yaml`, `pnpm-workspace.yaml`, or `package-lock.json` may ever exist in this plugin; the only lockfile is `bun.lock`. Native postinstall builds are declared via `trustedDependencies` in `package.json`, never via pnpm `onlyBuiltDependencies` or npm scripts
- Import contract or SDK types from `@opencode-ai/*` — fork contract types (`SystemPromptMetadata` etc.) come from `@wopal/ellamaka-plugin`, SDK consumers (`createOpencodeClient`, `Model`) come from `@wopal/ellamaka-sdk`; hand-copying fork types in `types.ts` is forbidden (a residual local definition duplicates the contract and drifts silently)
- Use `^` prefix for LanceDB — `@lancedb/lancedb` and `@lancedb/lancedb-darwin-x64` must have matching exact versions (currently `0.22.3`); ABI incompatibility crashes the memory system
- Directly concatenate injection content in `system-transform.ts`
- Cross-use loggers across modules

## Debug Switches

| Variable | Default | Description |
|----------|---------|-------------|
| `WOPAL_PLUGIN_LOG_LEVEL` | `info` | Log threshold: trace/debug/info/warn/error/fatal (env override; config `pluginConfig["wopal-plugin"].logLevel` is the default source) |
| `WOPAL_PLUGIN_LOG_FILE` | `<cwd>/.wopal-space/logs/wopal-plugin.log` | Log file path (env override; config `pluginConfig["wopal-plugin"].logFile` is the default source) |
| `WOPAL_PLUGIN_LOG_MODULES` | (empty) | Module filter (comma-separated), empty=all. Options: core/rules/task/memory/context (env override; config `pluginConfig["wopal-plugin"].logModules` is the default source) |
| `ELLAMAKA_LOG_LEVEL` | (unset) | Host unified log level fallback (DEBUG/INFO/WARN/ERROR, normalized to lowercase). Effective only when neither `WOPAL_PLUGIN_LOG_LEVEL` nor config `logLevel` yields a valid level; read from the real process environment only, never from `.env` |

## Config Nodes (`wopal.pluginConfig["wopal-plugin"]`)

Feature switches and connection settings live in the `wopal.pluginConfig["wopal-plugin"]` entry of the three-layer settings (`global` → `space-public` → `space-local`, later wins). The engine deep-merges the layers and delivers the effective entry through `PluginInput.pluginConfig`; the plugin consumes the in-memory slice and never reads settings files.

| Node | Fields | Notes |
|------|--------|-------|
| `rules` | `enabled` | Default `false`. Opt-in: rule discovery and injection run only when set to `true` |
| `memory` | `enabled`, `injection` | Default both `true`; `injection=false` stops auto-injection but keeps `memory_manage` and search |
| `context` | `enabled` | Default `true`; gates title generation, auto-recovery, and distillation; compaction always on |
| `llm` | `baseUrl`, `model`, `apiKey` | apiKey supports `$VAR`: resolved from `process.env` first, `.env` files as fallback; never store plaintext keys |
| `embedding` | `baseUrl`, `model`, `apiKey` | Same `$VAR` semantics as `llm` |
| `logLevel` / `logFile` / `logModules` | — | Config is the default source; `WOPAL_PLUGIN_LOG_*` env vars override |

Precedence: built-in defaults < inline mount options (compatibility layer) < engine-delivered `pluginConfig["wopal-plugin"]`. The plugin layers them and validates strictly — invalid entries fail startup. Layer merging and the shape of the outer `wopal.pluginConfig` table are engine-owned.

`.env` files hold only secrets referenced via `$VAR` (e.g. `WOPAL_LLM_API_KEY`) plus the log diagnostic overrides; feature switches never go in `.env`.
