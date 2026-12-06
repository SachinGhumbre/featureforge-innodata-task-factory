import click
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
