"""pallets/click RepoAdapter: Python AST Capability Map, pytest runner, and Harbor Dockerfile."""
from __future__ import annotations

import ast
import subprocess
import sys
from pathlib import Path
from typing import Any

from featureforge.adapters.base import RepoAdapter


class ClickAdapter(RepoAdapter):
    name = "pallets/click"
    repo_url = "https://github.com/pallets/click.git"
    license_name = "BSD-3-Clause"
    language = "python"

    def build_capability_map(self, repo_path: Path) -> dict[str, Any]:
        src_dir = repo_path / "src" / "click"
        modules: dict[str, Any] = {}
        for py_file in sorted(src_dir.glob("*.py")):
            rel = str(py_file.relative_to(repo_path)).replace("\\", "/")
            tree = ast.parse(py_file.read_text(encoding="utf-8"))
            classes: dict[str, list[str]] = {}
            functions: list[str] = []
            for node in tree.body:
                if isinstance(node, ast.ClassDef):
                    methods = [n.name for n in node.body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))]
                    classes[node.name] = methods
                elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    functions.append(node.name)
            modules[rel] = {"classes": classes, "functions": functions}
        return {"repo": self.name, "language": self.language, "modules": modules}

    def run_test_suite(
        self, repo_path: Path, test_targets: list[str] | None = None, python_exe: str | None = None
    ) -> tuple[bool, list[str], str]:
        py = python_exe or sys.executable
        cmd = [py, "-m", "pytest", "-q", "-rA", "-W", "ignore::pytest.PytestRemovedIn10Warning"]
        if not test_targets and sys.platform == "win32":
            cmd.extend(["-k", "not test_echo_via_pager and not test_filename_formatting and not test_light_imports"])
        if test_targets:
            cmd.extend(test_targets)
        proc = subprocess.run(cmd, cwd=str(repo_path), capture_output=True, text=True)
        out = (proc.stdout or "") + "\n" + (proc.stderr or "")
        passed_nodes: list[str] = []
        for line in out.splitlines():
            if line.startswith("PASSED "):
                passed_nodes.append(line[len("PASSED "):].strip())
        return proc.returncode == 0, passed_nodes, out

    def render_dockerfile(self, base_commit: str) -> str:
        return (
            "FROM python:3.12-slim\n\n"
            "WORKDIR /app\n"
            "RUN apt-get update && apt-get install -y --no-install-recommends git && rm -rf /var/lib/apt/lists/*\n"
            f"RUN git clone --filter=blob:none https://github.com/pallets/click.git /app \\\n"
            f"    && git checkout {base_commit}\n"
            "RUN pip install --no-cache-dir -e . \"pytest<9\"\n"
            "ENV PYTHONDONTWRITEBYTECODE=1\n"
            "CMD [\"bash\"]\n"
        )
