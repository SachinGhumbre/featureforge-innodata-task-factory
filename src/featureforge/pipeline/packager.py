"""Stage 5: HarborPackager — Assembles strict Harbor 0.25.x task packages."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from featureforge.adapters.click_adapter import ClickAdapter
from featureforge.config import FactoryConfig


def compute_reward(
    regression_passed: int,
    regression_total: int,
    feature_passed: int,
    feature_total: int,
) -> float:
    """Exact Harbor reward formula:
    - 0.0 if any regression (pass_to_pass) test fails
    - 1.0 if all regression AND all feature (fail_to_pass) tests pass
    - feature_passed / feature_total otherwise
    """
    if regression_total <= 0 or regression_passed < regression_total:
        return 0.0
    if feature_total <= 0:
        return 0.0
    if feature_passed >= feature_total:
        return 1.0
    return round(feature_passed / feature_total, 4)


def render_task_toml(spec: dict[str, Any], cfg: FactoryConfig, base_commit: str) -> str:
    return (
        'version = "1.0"\n\n'
        "[metadata]\n"
        f'author_name = "FeatureForge"\n'
        f'difficulty = "{spec.get("difficulty", "medium")}"\n'
        f'category = "feature_development"\n'
        f'axis = "{spec["axis"]}"\n'
        f'repo = "{cfg.target_repo_url}"\n'
        f'base_commit = "{base_commit}"\n'
        f'license = "{cfg.target_license}"\n'
        'tags = ["python", "click", "cli", "feature-development"]\n\n'
        "[verifier]\n"
        f"timeout_sec = {float(cfg.verifier_timeout_sec)}\n\n"
        "[agent]\n"
        f"timeout_sec = {float(cfg.agent_timeout_sec)}\n\n"
        "[environment]\n"
        f"build_timeout_sec = {float(cfg.build_timeout_sec)}\n"
        "cpus = 2\n"
        'memory = "2G"\n'
        'storage = "5G"\n'
    )


def render_solve_sh() -> str:
    return (
        "#!/usr/bin/env bash\n"
        "set -euo pipefail\n"
        "cd /app\n"
        "git apply /solution/fix.patch\n"
    )


def render_test_sh(feature_test_filename: str) -> str:
    return (
        "#!/usr/bin/env bash\n"
        "set -uo pipefail\n"
        "mkdir -p /logs/verifier\n"
        "cd /app\n"
        f"python - << 'PYEOF'\n"
        "import json, subprocess, sys\n"
        "from pathlib import Path\n\n"
        "f2p = json.loads(Path('/tests/fail_to_pass.json').read_text())\n"
        "p2p = json.loads(Path('/tests/pass_to_pass.json').read_text())\n\n"
        "def run_nodes(nodes, extra_args=None):\n"
        "    if not nodes:\n"
        "        return 0\n"
        "    cmd = [sys.executable, '-m', 'pytest', '-q', '--tb=short']\n"
        "    if extra_args:\n"
        "        cmd.extend(extra_args)\n"
        "    else:\n"
        "        cmd.extend(nodes)\n"
        "    proc = subprocess.run(cmd, capture_output=True, text=True)\n"
        "    print(proc.stdout)\n"
        "    if proc.stderr:\n"
        "        print(proc.stderr)\n"
        "    passed = 0\n"
        "    for line in proc.stdout.splitlines():\n"
        "        if ' passed' in line:\n"
        "            for part in line.split():\n"
        "                if part.isdigit():\n"
        "                    passed = int(part)\n"
        "                    break\n"
        "    return passed if proc.returncode == 0 else min(passed, len(nodes) - 1)\n\n"
        "# 1. Run regression suite (pass_to_pass)\n"
        "reg_proc = subprocess.run([sys.executable, '-m', 'pytest', '-q', 'tests/'], capture_output=True, text=True)\n"
        "print('=== REGRESSION ===')\n"
        "print(reg_proc.stdout)\n"
        "if reg_proc.stderr:\n"
        "    print(reg_proc.stderr)\n"
        "reg_ok = (reg_proc.returncode == 0)\n\n"
        "# 2. Run new feature tests (fail_to_pass)\n"
        f"feat_proc = subprocess.run([sys.executable, '-m', 'pytest', '-v', '/tests/{feature_test_filename}'], capture_output=True, text=True)\n"
        "print('=== FEATURE ===')\n"
        "print(feat_proc.stdout)\n"
        "if feat_proc.stderr:\n"
        "    print(feat_proc.stderr)\n"
        "feat_passed = 0\n"
        "for line in feat_proc.stdout.splitlines():\n"
        "    if ' PASSED' in line:\n"
        "        feat_passed += 1\n"
        "feat_total = len(f2p)\n\n"
        "if not reg_ok:\n"
        "    reward = 0.0\n"
        "elif feat_total > 0 and feat_passed >= feat_total:\n"
        "    reward = 1.0\n"
        "elif feat_total > 0:\n"
        "    reward = round(feat_passed / feat_total, 4)\n"
        "else:\n"
        "    reward = 0.0\n\n"
        "Path('/logs/verifier/reward.txt').write_text(f'{reward}\\n', encoding='utf-8')\n"
        "print(f'REWARD={reward} (reg_ok={reg_ok}, feat={feat_passed}/{feat_total})')\n"
        "PYEOF\n"
    )


def package_task(
    cfg: FactoryConfig,
    adapter: ClickAdapter,
    spec: dict[str, Any],
    base_commit: str,
    instruction_md: str,
    fix_patch: str,
    feature_test_filename: str,
    feature_test_code: str,
    fail_to_pass: list[str],
    pass_to_pass: list[str],
) -> Path:
    """Write a complete Harbor 0.25.x task package under outputs/tasks/<slug>/."""
    task_dir = cfg.outputs_dir / spec["slug"]
    env_dir = task_dir / "environment"
    sol_dir = task_dir / "solution"
    tst_dir = task_dir / "tests"
    for d in (env_dir, sol_dir, tst_dir):
        d.mkdir(parents=True, exist_ok=True)

    (task_dir / "instruction.md").write_text(instruction_md, encoding="utf-8", newline="\n")
    (task_dir / "task.toml").write_text(render_task_toml(spec, cfg, base_commit), encoding="utf-8", newline="\n")
    (env_dir / "Dockerfile").write_text(adapter.render_dockerfile(base_commit), encoding="utf-8", newline="\n")

    (sol_dir / "fix.patch").write_text(fix_patch, encoding="utf-8", newline="\n")
    solve_sh = sol_dir / "solve.sh"
    solve_sh.write_text(render_solve_sh(), encoding="utf-8", newline="\n")

    (tst_dir / feature_test_filename).write_text(feature_test_code, encoding="utf-8", newline="\n")
    (tst_dir / "fail_to_pass.json").write_text(json.dumps(fail_to_pass, indent=2) + "\n", encoding="utf-8", newline="\n")
    (tst_dir / "pass_to_pass.json").write_text(json.dumps(pass_to_pass, indent=2) + "\n", encoding="utf-8", newline="\n")
    test_sh = tst_dir / "test.sh"
    test_sh.write_text(render_test_sh(feature_test_filename), encoding="utf-8", newline="\n")

    return task_dir
