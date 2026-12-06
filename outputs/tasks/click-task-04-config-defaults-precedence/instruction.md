# Feature Specification: Add Layered Config-Defaults Decorator with Strict Precedence Rules

## 1. Motivation
Enterprise CLIs load defaults from configuration mappings (JSON/TOML/dicts) while preserving Click's strict precedence: explicit CLI flag > environment variable > config mapping > parameter default.

## 2. Public API & Signature Changes
- Add `config_defaults(mapping_or_callable, section: str | None = None)` decorator in `click.decorators`.
- Attaches a default-map overlay to the decorated `Command` (merging into `ctx.default_map` before parameter resolution without mutating the caller's dict).

## 3. Behavioral Rules & Edge Cases
- Accept either a static `dict[str, Any]` or a zero-arg callable returning a `dict[str, Any]` evaluated at invocation time.
- When `section` is specified, extract `data.get(section, {})` safely (treating missing section as `{}`).
- Precedence order must be strictly: CLI argument > Environment variable (`envvar`) > `config_defaults` > `Option(default=...)`.
- If `ctx.default_map` is already provided by the caller (e.g., via `cli(default_map=...)`), caller-supplied `default_map` keys take precedence over `config_defaults`.
- Works cleanly on both standalone `@click.command()` and `@click.group()` subcommands.

## 4. Backward Compatibility & Constraints
All existing decorators (`@command`, `@group`, `@option`, `@argument`, `@pass_context`) must retain identical signatures and behavior.
