"""FeatureForge CLI: `featureforge run|validate|mutate|report`."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from featureforge.config import FactoryConfig
from featureforge.pipeline.orchestrator import run_factory
from featureforge.validation.diversity_scorer import compute_diversity_matrix
from featureforge.validation.harbor_runner import run_harbor_agent
from featureforge.validation.mutation_tester import run_mutation_testing


def _task_dirs(cfg: FactoryConfig) -> list[Path]:
    if not cfg.outputs_dir.exists():
        return []
    return sorted(p for p in cfg.outputs_dir.iterdir() if p.is_dir() and (p / "task.toml").exists())


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="featureforge", description="Automated Coding Task Factory for Harbor 0.25.x")
    sub = parser.add_subparsers(dest="command", required=True)

    p_run = sub.add_parser("run", help="Run full 5-stage factory + 3-gate validation")
    p_run.add_argument("--skip-harbor", action="store_true", help="Skip Docker Harbor nop/oracle runs")
    p_run.add_argument("--skip-mutate", action="store_true", help="Skip AST/logic mutation testing")

    sub.add_parser("validate", help="Run Harbor nop (0.0) & oracle (1.0) across packaged tasks")
    sub.add_parser("mutate", help="Run mutation testing across packaged tasks")
    sub.add_parser("report", help="Print latest validation metrics summary")

    args = parser.parse_args(argv)
    cfg = FactoryConfig()

    if args.command == "run":
        res = run_factory(cfg, run_harbor=not args.skip_harbor, run_mutations=not args.skip_mutate)
        print(json.dumps({"base_commit": res["base_commit"], "tasks": len(res["tasks"]), "diversity": res["diversity"]}, indent=2))
        return 0

    if args.command == "validate":
        out = []
        for td in _task_dirs(cfg):
            nop = run_harbor_agent(td, "nop", cfg.harbor_logs_dir)
            ora = run_harbor_agent(td, "oracle", cfg.harbor_logs_dir)
            out.append({"task": td.name, "nop": nop["reward"], "oracle": ora["reward"]})
        print(json.dumps(out, indent=2))
        return 0

    if args.command == "mutate":
        repo_path = cfg.repos_dir / "click"
        base_commit = json.loads((cfg.reports_dir / "metrics.json").read_text())["base_commit"]
        out = [run_mutation_testing(repo_path, base_commit, td, cfg.worktrees_dir) for td in _task_dirs(cfg)]
        print(json.dumps(out, indent=2))
        return 0

    if args.command == "report":
        rp = cfg.reports_dir / "validation_report.md"
        if rp.exists():
            print(rp.read_text(encoding="utf-8"))
        else:
            print("No validation_report.md found yet. Run `featureforge run` first.")
        return 0

    return 1


if __name__ == "__main__":
    raise SystemExit(main())
