"""Stage 2: DiversityPlanner — 5-axis orthogonal feature planner + upstream novelty check."""
from __future__ import annotations

from pathlib import Path
from typing import Any

from featureforge.llm_client import LlmClient


ORTHOGONAL_SPECS: list[dict[str, Any]] = [
    {
        "index": 1,
        "slug": "click-task-01-duration-param-type",
        "axis": "Axis 1: Parameter Type / Value Validation & Coercion Rules",
        "title": "Add DurationParamType (DURATION) with Unit Conversion and Bounds Validation",
        "target_file": "src/click/types.py",
        "novelty_symbol": "DurationParamType",
        "difficulty": "medium",
        "motivation": (
            "CLI tools frequently accept timeout, TTL, and retry-delay options as human-readable "
            "durations (e.g., '30s', '5m', '1h30m', '500ms'). Click currently provides IntRange "
            "and FloatRange but lacks a built-in duration parameter type."
        ),
        "api_spec": (
            "- Add `DurationParamType(ParamType)` in `click.types` (exported as `DurationParamType` and singleton `DURATION` in `click.types`).\n"
            "- Constructor signature: `DurationParamType(unit: str = 'seconds', min_seconds: float | None = None, max_seconds: float | None = None)`.\n"
            "- Supported `unit` values: `'seconds'` (returns `float`), `'milliseconds'` (returns `float`), `'timedelta'` (returns `datetime.timedelta`). Raise `ValueError` for unknown `unit`."
        ),
        "rules": [
            "Accept integer/float numeric values directly as seconds (e.g., `15` -> `15.0` seconds).",
            "Parse case-insensitive duration strings with units `ms`, `s`, `m`, `h`, `d` and compound expressions such as `'1h30m15s'` or `'2m 500ms'`.",
            "Reject negative values, empty/whitespace strings, or unknown unit suffixes via `self.fail(...)` with a clear error message.",
            "Enforce `min_seconds` and `max_seconds` inclusive bounds when provided; fail via `self.fail(...)` if out of range.",
            "Preserve existing `ParamType` contract (`name = 'duration'`, `convert(value, param, ctx)`)."
        ],
        "compatibility": "All existing `click.types` classes (`INT`, `FLOAT`, `STRING`, `DateTime`, etc.) and signatures must remain completely unchanged.",
    },
    {
        "index": 2,
        "slug": "click-task-02-group-lifecycle-hooks",
        "axis": "Axis 2: Command / Group Dispatch & Lifecycle Hooks",
        "title": "Add before_invoke and after_invoke Lifecycle Hooks on click.Group",
        "target_file": "src/click/core.py",
        "novelty_symbol": "before_invoke",
        "difficulty": "medium",
        "motivation": (
            "Multi-command CLIs often need deterministic pre-flight setup (telemetry, auth checks) "
            "and post-execution cleanup or auditing around whichever subcommand is dispatched, "
            "without duplicating boilerplate in every `@group.command()`."
        ),
        "api_spec": (
            "- Add `before_invoke(self, f)` and `after_invoke(self, f)` decorator/registration methods on `click.Group` in `click.core`.\n"
            "- `before_invoke` callbacks receive `(ctx: Context, subcommand_name: str)` before the resolved subcommand's `invoke(ctx)` runs.\n"
            "- `after_invoke` callbacks receive `(ctx: Context, subcommand_name: str, result: Any)` in a `finally`-safe or post-dispatch path."
        ),
        "rules": [
            "Multiple `before_invoke` and `after_invoke` hooks may be registered on a `Group` and must execute in FIFO registration order.",
            "Hooks must fire when invoking a resolved subcommand through `Group.invoke(ctx)` (including via `CliRunner`).",
            "If `before_invoke` raises `ClickException` or `Abort`, subcommand execution must not proceed.",
            "If `after_invoke` returns a non-`None` value, or if it returns `None`, the original subcommand return value is preserved unless an exception is raised.",
            "Commands without registered hooks must have zero behavioral change."
        ],
        "compatibility": "Existing `Group.result_callback`, `Group.chain`, and `invoke_without_command` behaviors must remain 100% backward compatible.",
    },
    {
        "index": 3,
        "slug": "click-task-03-structured-help-schema",
        "axis": "Axis 3: Help / Usage Formatting & Structured Introspection",
        "title": "Add Structured JSON Command Schema Introspection in click.formatting",
        "target_file": "src/click/formatting.py",
        "novelty_symbol": "export_command_schema",
        "difficulty": "medium",
        "motivation": (
            "AI agents, IDE extensions, and documentation generators increasingly consume Click "
            "command trees programmatically rather than scraping plain-text `--help` output."
        ),
        "api_spec": (
            "- Add `export_command_schema(command, ctx=None) -> dict[str, Any]` and `format_command_schema_json(command, ctx=None, indent: int = 2) -> str` in `click.formatting`.\n"
            "- Add `HelpFormatter.write_structured_json(self, data: dict[str, Any], indent: int = 2) -> None` to write valid JSON into the formatter buffer."
        ),
        "rules": [
            "Returned dictionary must include keys: `'name'`, `'help'`, `'hidden'`, `'params'`, and `'subcommands'`.",
            "Each entry in `'params'` must include `'name'`, `'param_type_name'`, `'opts'`, `'required'`, `'multiple'`, `'is_flag'`, `'default'`, and `'envvar'`.",
            "For `Group` / `MultiCommand` instances, `'subcommands'` must recursively map subcommand names to their schemas while omitting hidden subcommands only when `include_hidden=False` (default `True` includes `'hidden': bool`).",
            "`default` values that are non-JSON-serializable (e.g. `Sentinel.UNSET` or callables) must be safely normalized to `None` or `str` so `json.dumps` never fails.",
            "`format_command_schema_json` must return valid JSON parseable by `json.loads`."
        ],
        "compatibility": "Existing `HelpFormatter` text-wrapping and section formatting methods must remain unchanged.",
    },
    {
        "index": 4,
        "slug": "click-task-04-config-defaults-precedence",
        "axis": "Axis 4: Context / Env & Config Resolution Precedence",
        "title": "Add Layered Config-Defaults Decorator with Strict Precedence Rules",
        "target_file": "src/click/decorators.py",
        "novelty_symbol": "config_defaults",
        "difficulty": "medium",
        "motivation": (
            "Enterprise CLIs load defaults from configuration mappings (JSON/TOML/dicts) while "
            "preserving Click's strict precedence: explicit CLI flag > environment variable > "
            "config mapping > parameter default."
        ),
        "api_spec": (
            "- Add `config_defaults(mapping_or_callable, section: str | None = None)` decorator in `click.decorators`.\n"
            "- Attaches a default-map overlay to the decorated `Command` (merging into `ctx.default_map` before parameter resolution without mutating the caller's dict)."
        ),
        "rules": [
            "Accept either a static `dict[str, Any]` or a zero-arg callable returning a `dict[str, Any]` evaluated at invocation time.",
            "When `section` is specified, extract `data.get(section, {})` safely (treating missing section as `{}`).",
            "Precedence order must be strictly: CLI argument > Environment variable (`envvar`) > `config_defaults` > `Option(default=...)`.",
            "If `ctx.default_map` is already provided by the caller (e.g., via `cli(default_map=...)`), caller-supplied `default_map` keys take precedence over `config_defaults`.",
            "Works cleanly on both standalone `@click.command()` and `@click.group()` subcommands."
        ],
        "compatibility": "All existing decorators (`@command`, `@group`, `@option`, `@argument`, `@pass_context`) must retain identical signatures and behavior.",
    },
    {
        "index": 5,
        "slug": "click-task-05-shell-completion-matching",
        "axis": "Axis 5: Shell Completion / Interactive Prompt Behavior",
        "title": "Add Configurable Completion Matching Modes (prefix, substring, fuzzy) in ShellComplete",
        "target_file": "src/click/shell_completion.py",
        "novelty_symbol": "match_completions",
        "difficulty": "medium",
        "motivation": (
            "Large CLIs with dozens of subcommands and dynamic values benefit from flexible "
            "completion matching (case-insensitive substring or ordered subsequence fuzzy matching) "
            "rather than strict case-sensitive prefix matching alone."
        ),
        "api_spec": (
            "- Add `match_completions(items: Iterable[CompletionItem], incomplete: str, mode: str = 'prefix', case_sensitive: bool = False) -> list[CompletionItem]` in `click.shell_completion`.\n"
            "- Extend `ShellComplete.__init__(..., match_mode: str = 'prefix', case_sensitive: bool = True)` and expose `ShellComplete.filter_completions(items, incomplete)`."
        ),
        "rules": [
            "Support `mode` values: `'prefix'`, `'substring'`, and `'fuzzy'` (ordered subsequence characters). Raise `ValueError` for unsupported `mode`.",
            "Preserve `CompletionItem` instances (`value`, `type`, `help`) without mutating them.",
            "In `'fuzzy'` mode, rank exact prefix matches before substring matches, and substring matches before sparse subsequence matches.",
            "When `incomplete` is empty (`''`), return all items in original order.",
            "Default `ShellComplete` behavior remains `'prefix'` with `case_sensitive=True` so existing shell completion scripts behave identically."
        ],
        "compatibility": "All existing `CompletionItem`, `BashComplete`, `ZshComplete`, and `FishComplete` outputs must remain backward compatible.",
    },
]


def verify_upstream_novelty(repo_path: Path, spec: dict[str, Any]) -> bool:
    """Confirm the planned feature symbol does not already exist upstream at base_commit."""
    target = repo_path / spec["target_file"]
    if not target.exists():
        raise FileNotFoundError(f"Target file missing at base_commit: {target}")
    content = target.read_text(encoding="utf-8")
    return spec["novelty_symbol"] not in content


def plan_features(repo_path: Path, llm: LlmClient | None = None) -> list[dict[str, Any]]:
    """Validate novelty of all 5 orthogonal feature specifications against base_commit."""
    planned: list[dict[str, Any]] = []
    for spec in ORTHOGONAL_SPECS:
        if not verify_upstream_novelty(repo_path, spec):
            raise RuntimeError(
                f"Novelty check failed: symbol '{spec['novelty_symbol']}' already exists in {spec['target_file']}"
            )
        planned.append(dict(spec))
    return planned
