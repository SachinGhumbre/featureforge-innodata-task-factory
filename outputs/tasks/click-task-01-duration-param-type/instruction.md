# Feature Specification: Add DurationParamType (DURATION) with Unit Conversion and Bounds Validation

## 1. Motivation
CLI tools frequently accept timeout, TTL, and retry-delay options as human-readable durations (e.g., '30s', '5m', '1h30m', '500ms'). Click currently provides IntRange and FloatRange but lacks a built-in duration parameter type.

## 2. Public API & Signature Changes
- Add `DurationParamType(ParamType)` in `click.types` (exported as `DurationParamType` and singleton `DURATION` in `click.types`).
- Constructor signature: `DurationParamType(unit: str = 'seconds', min_seconds: float | None = None, max_seconds: float | None = None)`.
- Supported `unit` values: `'seconds'` (returns `float`), `'milliseconds'` (returns `float`), `'timedelta'` (returns `datetime.timedelta`). Raise `ValueError` for unknown `unit`.

## 3. Behavioral Rules & Edge Cases
- Accept integer/float numeric values directly as seconds (e.g., `15` -> `15.0` seconds).
- Parse case-insensitive duration strings with units `ms`, `s`, `m`, `h`, `d` and compound expressions such as `'1h30m15s'` or `'2m 500ms'`.
- Reject negative values, empty/whitespace strings, or unknown unit suffixes via `self.fail(...)` with a clear error message.
- Enforce `min_seconds` and `max_seconds` inclusive bounds when provided; fail via `self.fail(...)` if out of range.
- Preserve existing `ParamType` contract (`name = 'duration'`, `convert(value, param, ctx)`).

## 4. Backward Compatibility & Constraints
All existing `click.types` classes (`INT`, `FLOAT`, `STRING`, `DateTime`, etc.) and signatures must remain completely unchanged.
