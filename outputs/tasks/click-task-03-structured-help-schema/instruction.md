# Feature Specification: Add Structured JSON Command Schema Introspection in click.formatting

## 1. Motivation
AI agents, IDE extensions, and documentation generators increasingly consume Click command trees programmatically rather than scraping plain-text `--help` output.

## 2. Public API & Signature Changes
- Add `export_command_schema(command, ctx=None) -> dict[str, Any]` and `format_command_schema_json(command, ctx=None, indent: int = 2) -> str` in `click.formatting`.
- Add `HelpFormatter.write_structured_json(self, data: dict[str, Any], indent: int = 2) -> None` to write valid JSON into the formatter buffer.

## 3. Behavioral Rules & Edge Cases
- Returned dictionary must include keys: `'name'`, `'help'`, `'hidden'`, `'params'`, and `'subcommands'`.
- Each entry in `'params'` must include `'name'`, `'param_type_name'`, `'opts'`, `'required'`, `'multiple'`, `'is_flag'`, `'default'`, and `'envvar'`.
- For `Group` / `MultiCommand` instances, `'subcommands'` must recursively map subcommand names to their schemas while omitting hidden subcommands only when `include_hidden=False` (default `True` includes `'hidden': bool`).
- `default` values that are non-JSON-serializable (e.g. `Sentinel.UNSET` or callables) must be safely normalized to `None` or `str` so `json.dumps` never fails.
- `format_command_schema_json` must return valid JSON parseable by `json.loads`.

## 4. Backward Compatibility & Constraints
Existing `HelpFormatter` text-wrapping and section formatting methods must remain unchanged.
