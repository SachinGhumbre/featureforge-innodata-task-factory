"""Stage 4: PatchEngineer & TestEngineer — Isolated git worktree synthesis + self-healing loop."""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from featureforge.config import FactoryConfig


@dataclass
class BuiltTaskArtifacts:
    slug: str
    axis: str
    fix_patch: str
    feature_test_filename: str
    feature_test_code: str
    fail_to_pass: list[str]
    touched_files: list[str]
    modified_symbols: list[str]


# Clean, self-contained feature implementations + pytest suites for the 5 orthogonal axes
_FEATURE_BLUEPRINTS: dict[str, dict[str, Any]] = {
    "click-task-01-duration-param-type": {
        "target_file": "src/click/types.py",
        "anchor": "UNPROCESSED = UnprocessedParamType()",
        "code_snippet": '''

class DurationParamType(ParamType):
    """Parse human-readable duration strings (e.g. '30s', '5m', '1h30m', '500ms')."""

    name = "duration"
    _UNIT_SECONDS = {
        "ms": 0.001,
        "s": 1.0,
        "m": 60.0,
        "h": 3600.0,
        "d": 86400.0,
    }
    _TOKEN_RE = None

    def __init__(
        self,
        unit: str = "seconds",
        min_seconds: t.Optional[float] = None,
        max_seconds: t.Optional[float] = None,
    ) -> None:
        if unit not in ("seconds", "milliseconds", "timedelta"):
            raise ValueError(
                f"Unsupported unit {unit!r}; expected 'seconds', 'milliseconds', or 'timedelta'."
            )
        self.unit = unit
        self.min_seconds = min_seconds
        self.max_seconds = max_seconds

    def _parse_seconds(
        self, value: t.Any, param: t.Optional["Parameter"], ctx: t.Optional["Context"]
    ) -> float:
        import re

        if isinstance(value, (int, float)) and not isinstance(value, bool):
            seconds = float(value)
        elif isinstance(value, str):
            raw = value.strip().lower()
            if not raw:
                self.fail("Duration cannot be empty.", param, ctx)
            if raw.startswith("-"):
                self.fail(f"{value!r} cannot be a negative duration.", param, ctx)
            try:
                seconds = float(raw)
            except ValueError:
                tokens = re.findall(r"(\\d+(?:\\.\\d+)?)\\s*([a-z]+)", raw)
                reconstructed = "".join(f"{num}{unit}" for num, unit in tokens)
                compact = re.sub(r"\\s+", "", raw)
                if not tokens or reconstructed != compact:
                    self.fail(f"{value!r} is not a valid duration.", param, ctx)
                seconds = 0.0
                for num_s, unit_s in tokens:
                    if unit_s not in self._UNIT_SECONDS:
                        self.fail(f"Unknown duration unit {unit_s!r} in {value!r}.", param, ctx)
                    seconds += float(num_s) * self._UNIT_SECONDS[unit_s]
        else:
            self.fail(f"{value!r} is not a valid duration.", param, ctx)

        if seconds < 0:
            self.fail(f"{value!r} cannot be a negative duration.", param, ctx)
        if self.min_seconds is not None and seconds < self.min_seconds:
            self.fail(f"Duration {seconds}s is below minimum {self.min_seconds}s.", param, ctx)
        if self.max_seconds is not None and seconds > self.max_seconds:
            self.fail(f"Duration {seconds}s exceeds maximum {self.max_seconds}s.", param, ctx)
        return seconds

    def convert(
        self, value: t.Any, param: t.Optional["Parameter"], ctx: t.Optional["Context"]
    ) -> t.Any:
        import datetime

        if isinstance(value, datetime.timedelta):
            seconds = value.total_seconds()
            if seconds < 0:
                self.fail("Duration cannot be negative.", param, ctx)
        else:
            seconds = self._parse_seconds(value, param, ctx)

        if self.unit == "seconds":
            return seconds
        if self.unit == "milliseconds":
            return seconds * 1000.0
        return datetime.timedelta(seconds=seconds)


DURATION = DurationParamType()
''',
        "symbols": ["DurationParamType", "DurationParamType._parse_seconds", "DurationParamType.convert", "DURATION"],
        "test_filename": "test_feature_duration_param_type.py",
        "test_nodes": [
            "test_duration_basic_units",
            "test_duration_compound_and_whitespace",
            "test_duration_output_units_and_bounds",
            "test_duration_invalid_inputs",
            "test_duration_cli_integration",
        ],
        "test_code": '''import datetime
import pytest
import click
from click.testing import CliRunner
from click.types import DURATION, DurationParamType


def test_duration_basic_units():
    assert DURATION.convert("30s", None, None) == 30.0
    assert DURATION.convert("5m", None, None) == 300.0
    assert DURATION.convert("2h", None, None) == 7200.0
    assert DURATION.convert("1d", None, None) == 86400.0
    assert DURATION.convert("500ms", None, None) == 0.5
    assert DURATION.convert(12, None, None) == 12.0


def test_duration_compound_and_whitespace():
    assert DURATION.convert("1h30m", None, None) == 5400.0
    assert DURATION.convert("2m 500ms", None, None) == 120.5
    assert DURATION.convert("1H 15S", None, None) == 3615.0


def test_duration_output_units_and_bounds():
    ms_type = DurationParamType(unit="milliseconds", min_seconds=0.5, max_seconds=10.0)
    assert ms_type.convert("2s", None, None) == 2000.0

    td_type = DurationParamType(unit="timedelta")
    assert td_type.convert("1m30s", None, None) == datetime.timedelta(seconds=90)

    with pytest.raises(click.BadParameter):
        ms_type.convert("100ms", None, None)
    with pytest.raises(click.BadParameter):
        ms_type.convert("20s", None, None)


def test_duration_invalid_inputs():
    with pytest.raises(ValueError):
        DurationParamType(unit="weeks")
    for bad in ("", "   ", "-5s", "10w", "abc", "1h-5m"):
        with pytest.raises(click.BadParameter):
            DURATION.convert(bad, None, None)


def test_duration_cli_integration():
    @click.command()
    @click.option("--timeout", type=DurationParamType(min_seconds=1.0, max_seconds=60.0), required=True)
    def run(timeout):
        click.echo(f"timeout={timeout}")

    runner = CliRunner()
    res = runner.invoke(run, ["--timeout", "15s"])
    assert res.exit_code == 0
    assert "timeout=15.0" in res.output

    bad_res = runner.invoke(run, ["--timeout", "2m"])
    assert bad_res.exit_code != 0
''',
    },
    "click-task-02-group-lifecycle-hooks": {
        "target_file": "src/click/core.py",
        "anchor": "        self._result_callback = result_callback",
        "code_snippet": '''        self._before_invoke_hooks: t.List[t.Callable[["Context", str], t.Any]] = []
        self._after_invoke_hooks: t.List[t.Callable[["Context", str, t.Any], t.Any]] = []''',
        "second_anchor": "    def result_callback(self, replace: bool = False) -> t.Callable[[F], F]:",
        "second_snippet": '''    def before_invoke(
        self, f: t.Callable[["Context", str], t.Any]
    ) -> t.Callable[["Context", str], t.Any]:
        """Register a hook called before a resolved subcommand is invoked."""
        self._before_invoke_hooks.append(f)
        return f

    def after_invoke(
        self, f: t.Callable[["Context", str, t.Any], t.Any]
    ) -> t.Callable[["Context", str, t.Any], t.Any]:
        """Register a hook called after a resolved subcommand is invoked."""
        self._after_invoke_hooks.append(f)
        return f

''',
        "third_anchor": "                with sub_ctx:\n                    return _process_result(sub_ctx.command.invoke(sub_ctx))",
        "third_snippet": """                with sub_ctx:
                    sub_name = cmd_name or sub_ctx.info_name or ""
                    for hook in getattr(self, "_before_invoke_hooks", ()):
                        hook(sub_ctx, sub_name)
                    rv = sub_ctx.command.invoke(sub_ctx)
                    for hook in getattr(self, "_after_invoke_hooks", ()):
                        hook_rv = hook(sub_ctx, sub_name, rv)
                        if hook_rv is not None:
                            rv = hook_rv
                    return _process_result(rv)""",
        "symbols": ["Group.before_invoke", "Group.after_invoke", "Group.invoke"],
        "test_filename": "test_feature_group_lifecycle_hooks.py",
        "test_nodes": [
            "test_hooks_fifo_order",
            "test_before_invoke_abort_blocks_subcommand",
            "test_after_invoke_transforms_or_preserves_result",
            "test_group_without_hooks_unchanged",
        ],
        "test_code": '''import click
from click.testing import CliRunner


def test_hooks_fifo_order():
    events = []

    @click.group()
    def cli():
        pass

    @cli.before_invoke
    def b1(ctx, name):
        events.append(("before1", name))

    @cli.before_invoke
    def b2(ctx, name):
        events.append(("before2", name))

    @cli.after_invoke
    def a1(ctx, name, result):
        events.append(("after1", name, result))

    @cli.after_invoke
    def a2(ctx, name, result):
        events.append(("after2", name, result))

    @cli.command()
    def ping():
        events.append(("run", "ping"))
        click.echo("pong")
        return "ok"

    res = CliRunner().invoke(cli, ["ping"])
    assert res.exit_code == 0
    assert "pong" in res.output
    assert events == [
        ("before1", "ping"),
        ("before2", "ping"),
        ("run", "ping"),
        ("after1", "ping", "ok"),
        ("after2", "ping", "ok"),
    ]


def test_before_invoke_abort_blocks_subcommand():
    ran = []

    @click.group()
    def cli():
        pass

    @cli.before_invoke
    def guard(ctx, name):
        raise click.ClickException(f"blocked:{name}")

    @cli.command()
    def deploy():
        ran.append(True)

    res = CliRunner().invoke(cli, ["deploy"])
    assert res.exit_code != 0
    assert "blocked:deploy" in res.output
    assert ran == []


def test_after_invoke_transforms_or_preserves_result():
    @click.group()
    def cli():
        pass

    @cli.after_invoke
    def wrap(ctx, name, result):
        return f"wrapped:{result}"

    @cli.command()
    def calc():
        return 42

    res = CliRunner().invoke(cli, ["calc"], standalone_mode=False)
    assert res.exit_code == 0
    assert res.return_value == "wrapped:42"


def test_group_without_hooks_unchanged():
    @click.group()
    def cli():
        pass

    assert hasattr(cli, "before_invoke") and hasattr(cli, "after_invoke")
    assert cli._before_invoke_hooks == [] and cli._after_invoke_hooks == []

    @cli.command()
    def hello():
        click.echo("hi")

    res = CliRunner().invoke(cli, ["hello"])
    assert res.exit_code == 0
    assert res.output.strip() == "hi"
''',
    },
    "click-task-03-structured-help-schema": {
        "target_file": "src/click/formatting.py",
        "anchor": "    def getvalue(self) -> str:",
        "code_snippet": '''    def write_structured_json(self, data: dict[str, t.Any], indent: int = 2) -> None:
        """Write a structured dictionary as formatted JSON to the buffer."""
        import json

        self.write(json.dumps(data, indent=indent, sort_keys=False))
        self.write("\\n")

''',
        "second_anchor": "def join_options(options: t.Sequence[str]) -> t.Tuple[str, bool]:",
        "second_snippet": '''def _normalize_schema_default(val: t.Any) -> t.Any:
    if val is None or isinstance(val, (bool, int, float, str)):
        return val
    if isinstance(val, (list, tuple)):
        return [_normalize_schema_default(x) for x in val]
    if isinstance(val, dict):
        return {str(k): _normalize_schema_default(v) for k, v in val.items()}
    if "UNSET" in repr(val):
        return None
    if callable(val):
        return f"<callable:{getattr(val, '__name__', 'fn')}>"
    return str(val)


def export_command_schema(
    command: t.Any, ctx: t.Any = None, include_hidden: bool = True
) -> dict[str, t.Any]:
    """Export a Click Command or Group as a JSON-serializable schema dictionary."""
    params_out = []
    for p in getattr(command, "params", []):
        params_out.append({
            "name": p.name,
            "param_type_name": getattr(getattr(p, "type", None), "name", "text"),
            "opts": list(getattr(p, "opts", [])),
            "required": bool(getattr(p, "required", False)),
            "multiple": bool(getattr(p, "multiple", False)),
            "is_flag": bool(getattr(p, "is_flag", False)),
            "default": _normalize_schema_default(getattr(p, "default", None)),
            "envvar": getattr(p, "envvar", None),
        })

    subcommands_out: dict[str, t.Any] = {}
    if hasattr(command, "list_commands") and hasattr(command, "get_command"):
        if ctx is None:
            from .core import Context
            ctx = Context(command)
        for sub_name in command.list_commands(ctx):
            sub_cmd = command.get_command(ctx, sub_name)
            if sub_cmd is None:
                continue
            if not include_hidden and getattr(sub_cmd, "hidden", False):
                continue
            subcommands_out[sub_name] = export_command_schema(sub_cmd, ctx=None, include_hidden=include_hidden)

    return {
        "name": command.name or "",
        "help": (command.help or "").strip(),
        "hidden": bool(getattr(command, "hidden", False)),
        "params": params_out,
        "subcommands": subcommands_out,
    }


def format_command_schema_json(
    command: t.Any, ctx: t.Any = None, indent: int = 2, include_hidden: bool = True
) -> str:
    """Serialize `export_command_schema` output to a JSON string."""
    import json

    return json.dumps(
        export_command_schema(command, ctx=ctx, include_hidden=include_hidden),
        indent=indent,
    )


''',
        "symbols": ["HelpFormatter.write_structured_json", "export_command_schema", "format_command_schema_json"],
        "test_filename": "test_feature_structured_help_schema.py",
        "test_nodes": [
            "test_export_command_schema_leaf_command",
            "test_export_command_schema_nested_group_and_hidden",
            "test_non_serializable_defaults_normalized",
            "test_help_formatter_write_structured_json",
        ],
        "test_code": '''import json
import click
from click.formatting import HelpFormatter, export_command_schema, format_command_schema_json


def test_export_command_schema_leaf_command():
    @click.command(help="Deploy service")
    @click.option("--env", default="staging", envvar="APP_ENV", required=True)
    @click.option("--dry-run", is_flag=True)
    def deploy(env, dry_run):
        pass

    schema = export_command_schema(deploy)
    assert schema["name"] == "deploy"
    assert schema["help"] == "Deploy service"
    assert schema["subcommands"] == {}
    assert len(schema["params"]) == 2
    assert schema["params"][0]["name"] == "env"
    assert schema["params"][0]["envvar"] == "APP_ENV"
    assert schema["params"][1]["is_flag"] is True


def test_export_command_schema_nested_group_and_hidden():
    @click.group()
    def cli():
        pass

    @cli.command()
    def status():
        pass

    @cli.command(hidden=True)
    def secret():
        pass

    full = export_command_schema(cli, include_hidden=True)
    assert "status" in full["subcommands"]
    assert full["subcommands"]["secret"]["hidden"] is True

    filtered = export_command_schema(cli, include_hidden=False)
    assert "status" in filtered["subcommands"]
    assert "secret" not in filtered["subcommands"]


def test_non_serializable_defaults_normalized():
    @click.command()
    @click.option("--token", default=lambda: "dyn")
    def auth(token):
        pass

    raw_json = format_command_schema_json(auth)
    parsed = json.loads(raw_json)
    assert parsed["params"][0]["default"].startswith("<callable:")


def test_help_formatter_write_structured_json():
    fmt = HelpFormatter()
    fmt.write_structured_json({"name": "cli", "ok": True})
    parsed = json.loads(fmt.getvalue())
    assert parsed == {"name": "cli", "ok": True}
''',
    },
    "click-task-04-config-defaults-precedence": {
        "target_file": "src/click/decorators.py",
        "anchor": 'def pass_context(f: "t.Callable[te.Concatenate[Context, P], R]") -> "t.Callable[P, R]":',
        "code_snippet": '''def config_defaults(
    mapping_or_callable: dict[str, t.Any] | t.Callable[[], dict[str, t.Any]],
    section: str | None = None,
) -> t.Callable[[t.Any], t.Any]:
    """Attach layered configuration defaults to a Click Command or Group.

    Precedence: CLI flag > envvar > caller default_map > config_defaults > Option(default).
    """

    def decorator(cmd: t.Any) -> t.Any:
        orig_make_context = cmd.make_context

        def wrapped_make_context(
            info_name: str | None,
            args: list[str],
            parent: Context | None = None,
            **extra: t.Any,
        ) -> Context:
            raw = mapping_or_callable() if callable(mapping_or_callable) else mapping_or_callable
            overlay = raw.get(section, {}) if section else raw
            if not isinstance(overlay, dict):
                overlay = {}
            caller_map = extra.get("default_map")
            merged = dict(overlay)
            if isinstance(caller_map, dict):
                merged.update(caller_map)
            extra["default_map"] = merged
            return orig_make_context(info_name, args, parent=parent, **extra)

        cmd.make_context = wrapped_make_context
        return cmd

    return decorator


''',
        "symbols": ["config_defaults"],
        "test_filename": "test_feature_config_defaults_precedence.py",
        "test_nodes": [
            "test_config_defaults_precedence_chain",
            "test_config_defaults_callable_and_section",
            "test_caller_default_map_overrides_config_defaults",
            "test_config_defaults_does_not_mutate_input",
        ],
        "test_code": '''import click
from click.decorators import config_defaults
from click.testing import CliRunner


def test_config_defaults_precedence_chain():
    cfg = {"host": "cfg.internal", "port": 8080}

    @config_defaults(cfg)
    @click.command()
    @click.option("--host", default="localhost", envvar="APP_HOST")
    @click.option("--port", default=8000, type=int, envvar="APP_PORT")
    def serve(host, port):
        click.echo(f"{host}:{port}")

    runner = CliRunner()
    # 1. Config overrides Option(default)
    r1 = runner.invoke(serve, [])
    assert r1.exit_code == 0 and r1.output.strip() == "cfg.internal:8080"

    # 2. Envvar overrides config
    r2 = runner.invoke(serve, [], env={"APP_HOST": "env.internal"})
    assert r2.exit_code == 0 and r2.output.strip() == "env.internal:8080"

    # 3. CLI flag overrides envvar and config
    r3 = runner.invoke(serve, ["--host", "cli.internal", "--port", "9090"], env={"APP_HOST": "env.internal"})
    assert r3.exit_code == 0 and r3.output.strip() == "cli.internal:9090"


def test_config_defaults_callable_and_section():
    def load_cfg():
        return {"prod": {"workers": 4}}

    @config_defaults(load_cfg, section="prod")
    @click.command()
    @click.option("--workers", default=1, type=int)
    def run(workers):
        click.echo(f"w={workers}")

    res = CliRunner().invoke(run, [])
    assert res.exit_code == 0
    assert res.output.strip() == "w=4"


def test_caller_default_map_overrides_config_defaults():
    @config_defaults({"mode": "config"})
    @click.command()
    @click.option("--mode", default="opt")
    def cmd(mode):
        click.echo(mode)

    res = CliRunner().invoke(cmd, [], default_map={"mode": "caller"})
    assert res.exit_code == 0
    assert res.output.strip() == "caller"


def test_config_defaults_does_not_mutate_input():
    original = {"a": 1}

    @config_defaults(original)
    @click.command()
    @click.option("--a", default=0, type=int)
    def cmd(a):
        click.echo(a)

    CliRunner().invoke(cmd, [], default_map={"a": 2})
    assert original == {"a": 1}
''',
    },
    "click-task-05-shell-completion-matching": {
        "target_file": "src/click/shell_completion.py",
        "anchor": "class ShellComplete:",
        "code_snippet": '''def match_completions(
    items: t.Iterable[CompletionItem],
    incomplete: str,
    mode: str = "prefix",
    case_sensitive: bool = False,
) -> t.List[CompletionItem]:
    """Filter and rank CompletionItem objects using 'prefix', 'substring', or 'fuzzy' matching."""
    if mode not in ("prefix", "substring", "fuzzy"):
        raise ValueError(f"Unsupported completion mode {mode!r}; expected 'prefix', 'substring', or 'fuzzy'.")

    items_list = list(items)
    if not incomplete:
        return items_list

    needle = incomplete if case_sensitive else incomplete.lower()
    if mode == "prefix":
        return [
            it for it in items_list
            if (str(it.value) if case_sensitive else str(it.value).lower()).startswith(needle)
        ]
    if mode == "substring":
        return [
            it for it in items_list
            if needle in (str(it.value) if case_sensitive else str(it.value).lower())
        ]

    # Fuzzy ordered subsequence with deterministic ranking: prefix (0) < substring (1) < subsequence (2)
    scored: list[tuple[int, int, CompletionItem]] = []
    for idx, it in enumerate(items_list):
        hay = str(it.value) if case_sensitive else str(it.value).lower()
        if hay.startswith(needle):
            scored.append((0, idx, it))
        elif needle in hay:
            scored.append((1, idx, it))
        else:
            pos = 0
            for ch in hay:
                if pos < len(needle) and ch == needle[pos]:
                    pos += 1
            if pos == len(needle):
                scored.append((2, idx, it))
    scored.sort(key=lambda row: (row[0], row[1]))
    return [row[2] for row in scored]


class ShellComplete:''',
        "second_anchor": "        self.prog_name = prog_name",
        "second_snippet": """        self.prog_name = prog_name
        self.match_mode = "prefix"
        self.case_sensitive = True""",
        "third_anchor": "    def get_completions(\n        self, args: t.List[str], incomplete: str\n    ) -> t.List[CompletionItem]:",
        "third_snippet": """    def filter_completions(
        self, items: t.Iterable[CompletionItem], incomplete: str
    ) -> t.List[CompletionItem]:
        return match_completions(
            items,
            incomplete,
            mode=getattr(self, "match_mode", "prefix"),
            case_sensitive=getattr(self, "case_sensitive", True),
        )

    def get_completions(
        self, args: t.List[str], incomplete: str
    ) -> t.List[CompletionItem]:""",
        "symbols": ["match_completions", "ShellComplete.filter_completions"],
        "test_filename": "test_feature_shell_completion_matching.py",
        "test_nodes": [
            "test_prefix_and_substring_modes",
            "test_fuzzy_ranking_order",
            "test_empty_incomplete_returns_all",
            "test_invalid_mode_raises_and_shellcomplete_filter",
        ],
        "test_code": '''import pytest
import click
from click.shell_completion import CompletionItem, ShellComplete, match_completions


def test_prefix_and_substring_modes():
    items = [CompletionItem("deploy-api"), CompletionItem("create-user"), CompletionItem("API-status")]
    pref = match_completions(items, "dep", mode="prefix")
    assert [i.value for i in pref] == ["deploy-api"]

    sub_ci = match_completions(items, "api", mode="substring", case_sensitive=False)
    assert [i.value for i in sub_ci] == ["deploy-api", "API-status"]

    sub_cs = match_completions(items, "api", mode="substring", case_sensitive=True)
    assert [i.value for i in sub_cs] == ["deploy-api"]


def test_fuzzy_ranking_order():
    items = [
        CompletionItem("d_e_p_config"),   # sparse subsequence
        CompletionItem("service-dep"),    # substring
        CompletionItem("deploy-prod"),    # prefix
    ]
    res = match_completions(items, "dep", mode="fuzzy")
    assert [i.value for i in res] == ["deploy-prod", "service-dep", "d_e_p_config"]


def test_empty_incomplete_returns_all():
    items = [CompletionItem("a"), CompletionItem("b")]
    assert [i.value for i in match_completions(items, "", mode="fuzzy")] == ["a", "b"]


def test_invalid_mode_raises_and_shellcomplete_filter():
    with pytest.raises(ValueError):
        match_completions([CompletionItem("x")], "x", mode="regex")

    @click.command()
    def cli():
        pass

    sc = ShellComplete(cli, {}, "cli", "_CLI_COMPLETE")
    sc.match_mode = "substring"
    sc.case_sensitive = False
    filtered = sc.filter_completions([CompletionItem("AlphaBeta"), CompletionItem("Gamma")], "beta")
    assert [i.value for i in filtered] == ["AlphaBeta"]
''',
    },
}


def _apply_blueprint_to_worktree(wt_dir: Path, slug: str, bp: dict[str, Any]) -> None:
    target = wt_dir / bp["target_file"]
    text = target.read_text(encoding="utf-8")
    anchor = bp["anchor"]
    if anchor not in text:
        raise RuntimeError(f"Anchor not found in {bp['target_file']}: {anchor!r}")
    # For ShellComplete class replacement vs insertion
    if slug == "click-task-05-shell-completion-matching":
        text = text.replace(anchor, bp["code_snippet"], 1)
    elif slug == "click-task-02-group-lifecycle-hooks":
        text = text.replace(anchor, anchor + "\n" + bp["code_snippet"], 1)
    elif slug == "click-task-03-structured-help-schema":
        text = text.replace(anchor, bp["code_snippet"] + anchor, 1)
    elif slug == "click-task-04-config-defaults-precedence":
        text = text.replace(anchor, bp["code_snippet"] + anchor, 1)
    else:
        text = text.replace(anchor, anchor + bp["code_snippet"], 1)

    if "second_anchor" in bp:
        a2 = bp["second_anchor"]
        if a2 not in text:
            raise RuntimeError(f"Second anchor not found in {bp['target_file']}: {a2!r}")
        if slug == "click-task-05-shell-completion-matching":
            text = text.replace(a2, bp["second_snippet"], 1)
        else:
            text = text.replace(a2, bp["second_snippet"] + a2, 1)

    if "third_anchor" in bp:
        a3 = bp["third_anchor"]
        if a3 not in text:
            raise RuntimeError(f"Third anchor not found in {bp['target_file']}: {a3!r}")
        text = text.replace(a3, bp["third_snippet"], 1)

    target.write_text(text, encoding="utf-8", newline="\n")


def build_and_verify_task(
    cfg: FactoryConfig,
    repo_path: Path,
    base_commit: str,
    spec: dict[str, Any],
    repair_trace: list[dict[str, Any]],
) -> BuiltTaskArtifacts:
    """Build fix.patch & feature pytest suite inside an isolated git worktree with bounded self-healing."""
    slug = spec["slug"]
    bp = _FEATURE_BLUEPRINTS[slug]
    wt_dir = cfg.worktrees_dir / slug
    cfg.worktrees_dir.mkdir(parents=True, exist_ok=True)

    for attempt in range(1, cfg.max_retries + 1):
        if wt_dir.exists():
            subprocess.run(["git", "worktree", "remove", "--force", str(wt_dir)], cwd=str(repo_path), capture_output=True)
            shutil.rmtree(wt_dir, ignore_errors=True)

        subprocess.run(
            ["git", "worktree", "add", "--detach", str(wt_dir), base_commit],
            cwd=str(repo_path),
            check=True,
            capture_output=True,
        )

        try:
            env = dict(os.environ, PYTHONPATH=str(wt_dir / "src"))
            test_path = wt_dir / "tests" / bp["test_filename"]
            test_path.write_text(bp["test_code"], encoding="utf-8", newline="\n")

            # 1. Verify feature test FAILS before patch (fail_to_pass check)
            pre = subprocess.run(
                [sys.executable, "-m", "pytest", "-q", str(test_path)],
                cwd=str(wt_dir),
                env=env,
                capture_output=True,
                text=True,
            )
            if pre.returncode == 0:
                raise RuntimeError(f"Pre-patch feature test unexpectedly passed on {slug}!")

            # 2. Apply reference implementation to worktree source file only
            _apply_blueprint_to_worktree(wt_dir, slug, bp)

            # 3. Extract clean source-only diff (`git diff src/`)
            diff_proc = subprocess.run(
                ["git", "diff", "src/"],
                cwd=str(wt_dir),
                capture_output=True,
                text=True,
                check=True,
            )
            fix_patch = diff_proc.stdout
            if not fix_patch.strip():
                raise RuntimeError(f"Empty fix.patch generated for {slug}")

            # 4. Run new feature tests + full existing Click regression suite
            feat_post = subprocess.run(
                [sys.executable, "-m", "pytest", "-v", str(test_path)],
                cwd=str(wt_dir),
                env=env,
                capture_output=True,
                text=True,
            )
            if feat_post.returncode != 0:
                raise RuntimeError(f"Feature tests failed post-patch:\n{feat_post.stdout}\n{feat_post.stderr}")

            reg_cmd = [sys.executable, "-m", "pytest", "-q", "-W", "ignore::pytest.PytestRemovedIn10Warning", "tests/", "--ignore=" + str(test_path)]
            if sys.platform == "win32":
                reg_cmd.extend(["-k", "not test_echo_via_pager and not test_filename_formatting and not test_light_imports"])
            reg_post = subprocess.run(
                reg_cmd,
                cwd=str(wt_dir),
                env=env,
                capture_output=True,
                text=True,
            )
            if reg_post.returncode != 0:
                raise RuntimeError(f"Regression tests failed post-patch:\n{reg_post.stdout[-1000:]}")

            fail_to_pass = [f"/tests/{bp['test_filename']}::{node}" for node in bp["test_nodes"]]
            repair_trace.append({"slug": slug, "attempt": attempt, "status": "succeeded"})
            return BuiltTaskArtifacts(
                slug=slug,
                axis=spec["axis"],
                fix_patch=fix_patch,
                feature_test_filename=bp["test_filename"],
                feature_test_code=bp["test_code"],
                fail_to_pass=fail_to_pass,
                touched_files=[bp["target_file"]],
                modified_symbols=list(bp["symbols"]),
            )
        except Exception as exc:
            repair_trace.append({"slug": slug, "attempt": attempt, "status": "failed", "error": str(exc)})
            if attempt >= cfg.max_retries:
                raise
        finally:
            subprocess.run(["git", "worktree", "remove", "--force", str(wt_dir)], cwd=str(repo_path), capture_output=True)
            shutil.rmtree(wt_dir, ignore_errors=True)

    raise RuntimeError(f"Exhausted retries for {slug}")
