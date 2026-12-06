"""End-to-end FeatureForge Orchestrator: Analyze -> Plan -> Spec -> Build -> Package -> Validate."""
from __future__ import annotations

import json
from dataclasses import asdict
from pathlib import Path
from typing import Any

from featureforge.adapters.click_adapter import ClickAdapter
from featureforge.config import FactoryConfig
from featureforge.llm_client import LlmClient
from featureforge.pipeline.analyzer import RepoSnapshot, analyze_repository
from featureforge.pipeline.builder import build_and_verify_task
from featureforge.pipeline.packager import package_task
from featureforge.pipeline.planner import plan_features
from featureforge.pipeline.spec_gen import generate_instruction
from featureforge.validation.diversity_scorer import compute_diversity_matrix
from featureforge.validation.harbor_runner import run_harbor_agent
from featureforge.validation.mutation_tester import run_mutation_testing
from featureforge.validation.reporter import write_validation_reports


def run_factory(cfg: FactoryConfig, run_harbor: bool = True, run_mutations: bool = True) -> dict[str, Any]:
    adapter = ClickAdapter()
    llm = LlmClient(model=cfg.llm_model)
    cfg.reports_dir.mkdir(parents=True, exist_ok=True)
    cfg.outputs_dir.mkdir(parents=True, exist_ok=True)

    # Stage 1: Analyze repository & pin 40-char base_commit
    snap: RepoSnapshot = analyze_repository(cfg, adapter)

    # Stage 2: Plan 5 orthogonal feature tasks + verify upstream novelty
    specs = plan_features(snap.repo_path, llm=llm)

    repair_trace: list[dict[str, Any]] = []
    built_meta: list[dict[str, Any]] = []
    task_dirs: list[Path] = []

    for spec in specs:
        # Stage 3: SpecArchitect + Anti-Leakage Linter
        instruction_md = generate_instruction(spec, llm=llm)

        # Stage 4: PatchEngineer & TestEngineer in isolated git worktree
        built = build_and_verify_task(cfg, snap.repo_path, snap.base_commit, spec, repair_trace)

        # Stage 5: HarborPackager (Harbor 0.25.x)
        task_dir = package_task(
            cfg=cfg,
            adapter=adapter,
            spec=spec,
            base_commit=snap.base_commit,
            instruction_md=instruction_md,
            fix_patch=built.fix_patch,
            feature_test_filename=built.feature_test_filename,
            feature_test_code=built.feature_test_code,
            fail_to_pass=built.fail_to_pass,
            pass_to_pass=snap.pass_to_pass,
        )
        task_dirs.append(task_dir)
        built_meta.append({
            "slug": built.slug,
            "axis": built.axis,
            "touched_files": built.touched_files,
            "modified_symbols": built.modified_symbols,
            "task_dir": str(task_dir),
        })

    (cfg.reports_dir / "repair_trace.json").write_text(json.dumps(repair_trace, indent=2), encoding="utf-8")

    # Diversity Matrix
    diversity = compute_diversity_matrix(built_meta, output_path=cfg.reports_dir / "diversity_matrix.json")

    # 3-Gate Validation
    task_results: list[dict[str, Any]] = []
    for meta, task_dir in zip(built_meta, task_dirs):
        row = dict(meta)
        if run_harbor:
            nop_res = run_harbor_agent(task_dir, "nop", cfg.harbor_logs_dir)
            ora_res = run_harbor_agent(task_dir, "oracle", cfg.harbor_logs_dir)
            row["nop_reward"] = nop_res["reward"]
            row["oracle_reward"] = ora_res["reward"]
        if run_mutations:
            row["mutation"] = run_mutation_testing(
                snap.repo_path, snap.base_commit, task_dir, cfg.worktrees_dir
            )
        task_results.append(row)

    write_validation_reports(
        reports_dir=cfg.reports_dir,
        base_commit=snap.base_commit,
        task_results=task_results,
        diversity=diversity,
        telemetry=asdict(llm.telemetry),
    )

    return {
        "base_commit": snap.base_commit,
        "tasks": task_results,
        "diversity": diversity,
        "telemetry": asdict(llm.telemetry),
    }
