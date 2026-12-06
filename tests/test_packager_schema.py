import json
import tomllib
from pathlib import Path
from featureforge.adapters.click_adapter import ClickAdapter
from featureforge.config import FactoryConfig
from featureforge.pipeline.packager import package_task


def test_packager_emits_harbor_schema(tmp_path: Path):
    cfg = FactoryConfig(project_root=tmp_path)
    spec = {"slug": "click-task-01-demo", "axis": "Axis 1", "difficulty": "medium"}
    sha = "a" * 40
    tdir = package_task(
        cfg=cfg,
        adapter=ClickAdapter(),
        spec=spec,
        base_commit=sha,
        instruction_md="# Demo Spec\n\n" + ("Details. " * 30),
        fix_patch="diff --git a/src/click/types.py b/src/click/types.py\n",
        feature_test_filename="test_feature_demo.py",
        feature_test_code="def test_x():\n    assert True\n",
        fail_to_pass=["/tests/test_feature_demo.py::test_x"],
        pass_to_pass=["tests/test_basic.py::test_ok"],
    )
    assert (tdir / "instruction.md").exists()
    assert (tdir / "environment" / "Dockerfile").exists()
    assert (tdir / "solution" / "fix.patch").exists()
    assert (tdir / "solution" / "solve.sh").exists()
    assert (tdir / "tests" / "test.sh").exists()
    toml_data = tomllib.loads((tdir / "task.toml").read_text(encoding="utf-8"))
    assert toml_data["metadata"]["base_commit"] == sha
    assert json.loads((tdir / "tests" / "fail_to_pass.json").read_text()) == ["/tests/test_feature_demo.py::test_x"]
