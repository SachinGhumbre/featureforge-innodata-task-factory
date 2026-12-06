import pytest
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
