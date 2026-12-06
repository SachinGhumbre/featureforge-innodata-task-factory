import json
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
