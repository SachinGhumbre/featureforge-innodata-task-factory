# FeatureForge — Automated 3-Gate Validation Report

- **Target Repository:** `pallets/click`
- **Pinned `base_commit`:** `934813e4d421071a1b3db3973c02fe2721359a6e`
- **Tasks Generated:** 5 (5 orthogonal behavioral axes)
- **Mean File Jaccard Distance:** `1.0`
- **Mean Symbol Jaccard Distance:** `1.0`
- **LLM Provider / Telemetry:** `deterministic-ast` (0 calls)

## Task Validation Matrix

| Task | Axis | Gate 1 (`nop`) | Gate 2 (`oracle`) | Gate 3 (Mutation Kill Rate) |
| :--- | :--- | :---: | :---: | :---: |
| `click-task-01-duration-param-type` | Axis 1: Parameter Type / Value Validation & Coercion Rules | `0.0` | `1.0` | `3/3` (100.0%) |
| `click-task-02-group-lifecycle-hooks` | Axis 2: Command / Group Dispatch & Lifecycle Hooks | `0.0` | `1.0` | `3/3` (100.0%) |
| `click-task-03-structured-help-schema` | Axis 3: Help / Usage Formatting & Structured Introspection | `0.0` | `1.0` | `3/3` (100.0%) |
| `click-task-04-config-defaults-precedence` | Axis 4: Context / Env & Config Resolution Precedence | `0.0` | `1.0` | `3/3` (100.0%) |
| `click-task-05-shell-completion-matching` | Axis 5: Shell Completion / Interactive Prompt Behavior | `0.0` | `1.0` | `3/3` (100.0%) |

## Pairwise Diversity Matrix

| Task A | Task B | File Jaccard Distance | Symbol Jaccard Distance |
| :--- | :--- | :---: | :---: |
| `click-task-01-duration-param-type` | `click-task-02-group-lifecycle-hooks` | `1.0` | `1.0` |
| `click-task-01-duration-param-type` | `click-task-03-structured-help-schema` | `1.0` | `1.0` |
| `click-task-01-duration-param-type` | `click-task-04-config-defaults-precedence` | `1.0` | `1.0` |
| `click-task-01-duration-param-type` | `click-task-05-shell-completion-matching` | `1.0` | `1.0` |
| `click-task-02-group-lifecycle-hooks` | `click-task-03-structured-help-schema` | `1.0` | `1.0` |
| `click-task-02-group-lifecycle-hooks` | `click-task-04-config-defaults-precedence` | `1.0` | `1.0` |
| `click-task-02-group-lifecycle-hooks` | `click-task-05-shell-completion-matching` | `1.0` | `1.0` |
| `click-task-03-structured-help-schema` | `click-task-04-config-defaults-precedence` | `1.0` | `1.0` |
| `click-task-03-structured-help-schema` | `click-task-05-shell-completion-matching` | `1.0` | `1.0` |
| `click-task-04-config-defaults-precedence` | `click-task-05-shell-completion-matching` | `1.0` | `1.0` |
