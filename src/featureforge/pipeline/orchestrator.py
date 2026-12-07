"""End-to-end FeatureForge Orchestrator: Analyze -> Plan -> Spec -> Build -> Package -> Validate."""
from __future__ import annotations

import json
import threading
import time
from contextlib import contextmanager
from dataclasses import asdict
from pathlib import Path
from typing import Any, Iterator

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


def _fmt_dur(seconds: float) -> str:
    sec = max(0, int(round(seconds)))
    m, s = divmod(sec, 60)
    return f"{m:02d}:{s:02d}"


def _print_bar(step: int, total: int, label: str, start_ts: float, est_total_sec: float) -> None:
    pct = min(100, int((step / max(1, total)) * 100))
    filled = int(24 * pct / 100)
    bar = "#" * filled + "-" * (24 - filled)
    elapsed = time.monotonic() - start_ts
    eta = max(0.0, est_total_sec - elapsed)
    print(f"[{bar}] {pct:3d}% | Elapsed: {_fmt_dur(elapsed)} | Est. Remaining: ~{_fmt_dur(eta)} | {label}", flush=True)


@contextmanager
def _heartbeat(label: str, typical_sec: int) -> Iterator[None]:
    stop = threading.Event()
    t0 = time.monotonic()

    def _beat() -> None:
        while not stop.wait(5.0):
            el = int(time.monotonic() - t0)
            print(f"   ... {label} ({el}s elapsed, typical ~{typical_sec}s)", flush=True)

    th = threading.Thread(target=_beat, daemon=True)
    th.start()
    try:
        yield
    finally:
        stop.set()
        th.join(timeout=1.0)


def run_factory(cfg: FactoryConfig, run_harbor: bool = True, run_mutations: bool = True) -> dict[str, Any]:
    adapter = ClickAdapter()
    llm = LlmClient(model=cfg.llm_model)
    cfg.reports_dir.mkdir(parents=True, exist_ok=True)
    cfg.outputs_dir.mkdir(parents=True, exist_ok=True)

    t_start = time.monotonic()
    # Dynamic total steps & rough time budget so users always see accurate progress + ETA
    total_steps = 2 + 5 + (10 if run_harbor else 0) + (5 if run_mutations else 0)
    est_total_sec = 25.0 + (380.0 if run_harbor else 0.0) + (20.0 if run_mutations else 0.0)
    cur = 0

    print(
        f"FeatureForge starting (estimated total runtime: ~{_fmt_dur(est_total_sec)}"
        f"{' with Harbor Docker validation' if run_harbor else ' fast local mode'})",
        flush=True,
    )

    # Stage 1: Analyze repository & pin 40-char base_commit
    cur += 1
    _print_bar(cur, total_steps, "Stage 1/5: RepoAnalyzer (checkout, baseline pytest & AST map)", t_start, est_total_sec)
    with _heartbeat("Cloning/verifying pallets/click & running 628 baseline tests", 15):
        snap: RepoSnapshot = analyze_repository(cfg, adapter)
    print(f"   -> Pinned base_commit={snap.base_commit} ({len(snap.pass_to_pass)} passing tests)", flush=True)

    # Stage 2: Plan 5 orthogonal feature tasks + verify upstream novelty
    cur += 1
    _print_bar(cur, total_steps, "Stage 2/5: DiversityPlanner (5 orthogonal axes & novelty check)", t_start, est_total_sec)
    specs = plan_features(snap.repo_path, llm=llm)

    repair_trace: list[dict[str, Any]] = []
    built_meta: list[dict[str, Any]] = []
    task_dirs: list[Path] = []

    for idx, spec in enumerate(specs, start=1):
        cur += 1
        _print_bar(cur, total_steps, f"Stage 3-5 ({idx}/{len(specs)}): Build & package {spec['slug']}", t_start, est_total_sec)
        instruction_md = generate_instruction(spec, llm=llm)
        built = build_and_verify_task(cfg, snap.repo_path, snap.base_commit, spec, repair_trace)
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
    print(
        f"   -> Diversity Matrix: file Jaccard={diversity['mean_file_jaccard_distance']}, "
        f"symbol Jaccard={diversity['mean_symbol_jaccard_distance']}",
        flush=True,
    )

    # 3-Gate Validation
    task_results: list[dict[str, Any]] = []
    for idx, (meta, task_dir) in enumerate(zip(built_meta, task_dirs), start=1):
        row = dict(meta)
        if run_harbor:
            cur += 1
            _print_bar(cur, total_steps, f"Gate 1/3 ({idx}/{len(task_dirs)}): Harbor nop -> {task_dir.name}", t_start, est_total_sec)
            with _heartbeat(f"Harbor nop container ({task_dir.name})", 40):
                nop_res = run_harbor_agent(task_dir, "nop", cfg.harbor_logs_dir)
            print(f"   -> nop reward = {nop_res['reward']}", flush=True)

            cur += 1
            _print_bar(cur, total_steps, f"Gate 2/3 ({idx}/{len(task_dirs)}): Harbor oracle -> {task_dir.name}", t_start, est_total_sec)
            with _heartbeat(f"Harbor oracle container ({task_dir.name})", 40):
                ora_res = run_harbor_agent(task_dir, "oracle", cfg.harbor_logs_dir)
            print(f"   -> oracle reward = {ora_res['reward']}", flush=True)
            row["nop_reward"] = nop_res["reward"]
            row["oracle_reward"] = ora_res["reward"]
        if run_mutations:
            cur += 1
            _print_bar(cur, total_steps, f"Gate 3/3 ({idx}/{len(task_dirs)}): Mutation test -> {task_dir.name}", t_start, est_total_sec)
            mut_res = run_mutation_testing(
                snap.repo_path, snap.base_commit, task_dir, cfg.worktrees_dir
            )
            print(f"   -> killed {mut_res['mutants_killed']}/{mut_res['mutants_total']} ({mut_res['kill_rate_pct']}%)", flush=True)
            row["mutation"] = mut_res
        task_results.append(row)

    write_validation_reports(
        reports_dir=cfg.reports_dir,
        base_commit=snap.base_commit,
        task_results=task_results,
        diversity=diversity,
        telemetry=asdict(llm.telemetry),
    )
    print(f"[########################] 100% | Completed in {_fmt_dur(time.monotonic() - t_start)}!", flush=True)

    return {
        "base_commit": snap.base_commit,
        "tasks": task_results,
        "diversity": diversity,
        "telemetry": asdict(llm.telemetry),
    }
