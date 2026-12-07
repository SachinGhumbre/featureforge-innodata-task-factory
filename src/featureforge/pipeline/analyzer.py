"""Stage 1: RepoAnalyzer — Clean checkout, 40-char SHA pinning, baseline pytest, AST Capability Map."""
from __future__ import annotations

import json
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from featureforge.adapters.click_adapter import ClickAdapter
from featureforge.config import FactoryConfig


@dataclass
class RepoSnapshot:
    repo_path: Path
    base_commit: str
    pass_to_pass: list[str]
    capability_map: dict[str, Any]


def _run_git(args: list[str], cwd: Path | None = None) -> str:
    proc = subprocess.run(
        ["git", *args],
        cwd=str(cwd) if cwd else None,
        capture_output=True,
        text=True,
        check=True,
    )
    return (proc.stdout or "").strip()


def analyze_repository(cfg: FactoryConfig, adapter: ClickAdapter) -> RepoSnapshot:
    cfg.repos_dir.mkdir(parents=True, exist_ok=True)
    repo_path = cfg.repos_dir / "click"
    if not (repo_path / ".git").exists():
        _run_git(["clone", "--quiet", cfg.target_repo_url, str(repo_path)])
    _run_git(["fetch", "--tags", "--quiet"], cwd=repo_path)
    _run_git(["checkout", "--force", cfg.pinned_tag_or_ref], cwd=repo_path)
    _run_git(["clean", "-fdx"], cwd=repo_path)

    dirty = _run_git(["status", "--porcelain"], cwd=repo_path)
    if dirty:
        raise RuntimeError(f"Repository working tree is not clean at {cfg.pinned_tag_or_ref}: {dirty}")

    base_commit = _run_git(["rev-parse", "HEAD"], cwd=repo_path)
    if len(base_commit) != 40:
        raise RuntimeError(f"Expected 40-char SHA, got: {base_commit}")

    # Install click editable into the active environment for baseline verification
    subprocess.run(
        [sys.executable, "-m", "pip", "install", "--disable-pip-version-check", "--quiet", "--no-deps", "-e", str(repo_path)],
        check=True,
    )

    ok, passed_nodes, out = adapter.run_test_suite(repo_path)
    if not ok or not passed_nodes:
        raise RuntimeError(f"Baseline pytest failed on {base_commit}:\n{out[-1500:]}")

    cap_map = adapter.build_capability_map(repo_path)
    cap_path = cfg.reports_dir / "capability_map.json"
    cfg.reports_dir.mkdir(parents=True, exist_ok=True)
    cap_path.write_text(json.dumps(cap_map, indent=2), encoding="utf-8")

    return RepoSnapshot(
        repo_path=repo_path,
        base_commit=base_commit,
        pass_to_pass=passed_nodes,
        capability_map=cap_map,
    )
