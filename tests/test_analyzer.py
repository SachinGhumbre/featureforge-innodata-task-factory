from pathlib import Path
from featureforge.adapters.click_adapter import ClickAdapter


def test_click_adapter_ast_map(tmp_path: Path):
    pkg = tmp_path / "src" / "click"
    pkg.mkdir(parents=True)
    (pkg / "sample.py").write_text(
        "class Foo:\n    def bar(self):\n        return 1\n\ndef helper():\n    return 2\n",
        encoding="utf-8",
    )
    cap = ClickAdapter().build_capability_map(tmp_path)
    assert cap["repo"] == "pallets/click"
    mod = cap["modules"]["src/click/sample.py"]
    assert mod["classes"]["Foo"] == ["bar"]
    assert mod["functions"] == ["helper"]
