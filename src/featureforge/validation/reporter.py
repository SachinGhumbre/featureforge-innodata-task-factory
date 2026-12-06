"""Generates reports/validation_report.md and reports/metrics.json."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any


def write_validation_reports(
    reports_dir: Path,
    base_commit: str,
    task_results: list[dict[str, Any]],
    diversity: dict[str, Any],
    telemetry: dict[str, Any],
) -> tuple[Path, Path]:
    reports_dir.mkdir(parents=True, exist_ok=True)
    metrics_path = reports_dir / "metrics.json"
    report_path = reports_dir / "validation_report.md"

    metrics = {
        "target_repo": "pallets/click",
        "base_commit": base_commit,
        "harbor_version": "0.25.x",
        "tasks": task_results,
        "diversity": diversity,
        "llm_telemetry": telemetry,
    }
    metrics_path.write_text(json.dumps(metrics, indent=2), encoding="utf-8")

    lines = [
        "# FeatureForge — Automated 3-Gate Validation Report",
        "",
        f"- **Target Repository:** `pallets/click`",
        f"- **Pinned `base_commit`:** `{base_commit}`",
        f"- **Tasks Generated:** {len(task_results)} (5 orthogonal behavioral axes)",
        f"- **Mean File Jaccard Distance:** `{diversity.get('mean_file_jaccard_distance', 0.0)}`",
        f"- **Mean Symbol Jaccard Distance:** `{diversity.get('mean_symbol_jaccard_distance', 0.0)}`",
        f"- **LLM Provider / Telemetry:** `{telemetry.get('provider', 'deterministic-ast')}` ({telemetry.get('calls', 0)} calls)",
        "",
        "## Task Validation Matrix",
        "",
        "| Task | Axis | Gate 1 (`nop`) | Gate 2 (`oracle`) | Gate 3 (Mutation Kill Rate) |",
        "| :--- | :--- | :---: | :---: | :---: |",
    ]
    for t in task_results:
        nop_r = t.get("nop_reward")
        ora_r = t.get("oracle_reward")
        mut = t.get("mutation", {})
        lines.append(
            f"| `{t['slug']}` | {t['axis']} | `{nop_r}` | `{ora_r}` | "
            f"`{mut.get('mutants_killed', 0)}/{mut.get('mutants_total', 0)}` ({mut.get('kill_rate_pct', 0.0)}%) |"
        )

    lines.extend(["", "## Pairwise Diversity Matrix", "", "| Task A | Task B | File Jaccard Distance | Symbol Jaccard Distance |", "| :--- | :--- | :---: | :---: |"])
    for p in diversity.get("pairwise", []):
        lines.append(f"| `{p['task_a']}` | `{p['task_b']}` | `{p['file_jaccard_distance']}` | `{p['symbol_jaccard_distance']}` |")

    report_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return report_path, metrics_path
