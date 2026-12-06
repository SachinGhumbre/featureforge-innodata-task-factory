"""Configuration, pinned target repo metadata, and runtime settings."""
from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class FactoryConfig:
    project_root: Path = field(default_factory=lambda: Path(__file__).resolve().parents[2])
    target_repo_url: str = "https://github.com/pallets/click.git"
    target_repo_slug: str = "pallets/click"
    target_license: str = "BSD-3-Clause"
    # Latest stable pallets/click 8.x release commit (verified at runtime during analyzer stage)
    pinned_tag_or_ref: str = "8.1.8"
    max_retries: int = int(os.environ.get("FEATUREFORGE_MAX_RETRIES", "3"))
    agent_timeout_sec: int = 300
    verifier_timeout_sec: int = 300
    build_timeout_sec: int = 300
    llm_model: str = os.environ.get("FEATUREFORGE_MODEL", "gemini-2.5-flash")

    @property
    def repos_dir(self) -> Path:
        return self.project_root / ".repos"

    @property
    def worktrees_dir(self) -> Path:
        return self.project_root / ".worktrees"

    @property
    def outputs_dir(self) -> Path:
        return self.project_root / "outputs" / "tasks"

    @property
    def reports_dir(self) -> Path:
        return self.project_root / "reports"

    @property
    def harbor_logs_dir(self) -> Path:
        return self.reports_dir / "harbor_logs"
