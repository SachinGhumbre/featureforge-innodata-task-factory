# Feature Specification: Add before_invoke and after_invoke Lifecycle Hooks on click.Group

## 1. Motivation
Multi-command CLIs often need deterministic pre-flight setup (telemetry, auth checks) and post-execution cleanup or auditing around whichever subcommand is dispatched, without duplicating boilerplate in every `@group.command()`.

## 2. Public API & Signature Changes
- Add `before_invoke(self, f)` and `after_invoke(self, f)` decorator/registration methods on `click.Group` in `click.core`.
- `before_invoke` callbacks receive `(ctx: Context, subcommand_name: str)` before the resolved subcommand's `invoke(ctx)` runs.
- `after_invoke` callbacks receive `(ctx: Context, subcommand_name: str, result: Any)` in a `finally`-safe or post-dispatch path.

## 3. Behavioral Rules & Edge Cases
- Multiple `before_invoke` and `after_invoke` hooks may be registered on a `Group` and must execute in FIFO registration order.
- Hooks must fire when invoking a resolved subcommand through `Group.invoke(ctx)` (including via `CliRunner`).
- If `before_invoke` raises `ClickException` or `Abort`, subcommand execution must not proceed.
- If `after_invoke` returns a non-`None` value, or if it returns `None`, the original subcommand return value is preserved unless an exception is raised.
- Commands without registered hooks must have zero behavioral change.

## 4. Backward Compatibility & Constraints
Existing `Group.result_callback`, `Group.chain`, and `invoke_without_command` behaviors must remain 100% backward compatible.
