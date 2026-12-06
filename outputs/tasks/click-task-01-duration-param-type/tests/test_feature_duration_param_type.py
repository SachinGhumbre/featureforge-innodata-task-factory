import datetime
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
