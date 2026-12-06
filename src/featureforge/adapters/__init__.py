"""Abstract RepoAdapter interface — extensible to colinhacks/zod (TypeScript) and jsoncpp (C++)."""
from __future__ import annotations

from abc import ABC, abstractmethod
from pathlib import Path
from typing import Any


class RepoAdapter(ABC):
    name: str
    repo_url: str
    license_name: str
    language: str

    @abstractmethod
    def build_capability_map(self, repo_path: Path) -> dict[str, Any]:
        """Return AST / symbol capability map of the repository."""

    @abstractmethod
    def run_test_suite(self, repo_path: Path, test_targets: list[str] | None = None) -> tuple[bool, list[str], str]:
        """Execute repo test runner and return (all_passed, passed_node_ids, raw_output)."""

    @abstractmethod
    def render_dockerfile(self, base_commit: str) -> str:
        """Render an offline-safe Harbor environment/Dockerfile pinned to base_commit."""
