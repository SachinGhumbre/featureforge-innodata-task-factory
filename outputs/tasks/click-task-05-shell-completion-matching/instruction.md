# Feature Specification: Add Configurable Completion Matching Modes (prefix, substring, fuzzy) in ShellComplete

## 1. Motivation
Large CLIs with dozens of subcommands and dynamic values benefit from flexible completion matching (case-insensitive substring or ordered subsequence fuzzy matching) rather than strict case-sensitive prefix matching alone.

## 2. Public API & Signature Changes
- Add `match_completions(items: Iterable[CompletionItem], incomplete: str, mode: str = 'prefix', case_sensitive: bool = False) -> list[CompletionItem]` in `click.shell_completion`.
- Extend `ShellComplete.__init__(..., match_mode: str = 'prefix', case_sensitive: bool = True)` and expose `ShellComplete.filter_completions(items, incomplete)`.

## 3. Behavioral Rules & Edge Cases
- Support `mode` values: `'prefix'`, `'substring'`, and `'fuzzy'` (ordered subsequence characters). Raise `ValueError` for unsupported `mode`.
- Preserve `CompletionItem` instances (`value`, `type`, `help`) without mutating them.
- In `'fuzzy'` mode, rank exact prefix matches before substring matches, and substring matches before sparse subsequence matches.
- When `incomplete` is empty (`''`), return all items in original order.
- Default `ShellComplete` behavior remains `'prefix'` with `case_sensitive=True` so existing shell completion scripts behave identically.

## 4. Backward Compatibility & Constraints
All existing `CompletionItem`, `BashComplete`, `ZshComplete`, and `FishComplete` outputs must remain backward compatible.
