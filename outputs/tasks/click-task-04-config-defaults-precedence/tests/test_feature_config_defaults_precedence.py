import click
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
