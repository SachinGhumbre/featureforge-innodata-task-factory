"""Executes Harbor 0.25.x Gate 1 (`nop` = 0.0) & Gate 2 (`oracle` = 1.0) on packaged tasks."""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any


def _find_harbor_exe() -> str:
    venv_harbor = Path(sys.executable).parent / ("harbor.exe" if sys.platform == "win32" else "harbor")
    if venv_harbor.exists():
        return str(venv_harbor)
    found = shutil.which("harbor")
    if found:
        return found
    raise FileNotFoundError("harbor CLI not found in .venv or PATH")


def _extract_reward(out_dir: Path) -> float | None:
    for p in out_dir.rglob("reward.txt"):
        try:
            return float(p.read_text(encoding="utf-8").strip())
        except Exception:
            continue
    for p in out_dir.rglob("result.json"):
        try:
            data = json.loads(p.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                if "reward" in data and data["reward"] is not None:
                    return float(data["reward"])
                rewards = (data.get("verifier_result") or {}).get("rewards") or {}
                if "reward" in rewards:
                    return float(rewards["reward"])
        except Exception:
            continue
    return None


def run_harbor_agent(task_dir: Path, agent: str, logs_root: Path) -> dict[str, Any]:
    """Run `harbor run -p <task_dir> -a <agent> -k 1 -o <out_dir> --no-delete -y`."""
    harbor_exe = _find_harbor_exe()
    out_dir = logs_root / task_dir.name / agent
    if out_dir.exists():
        shutil.rmtree(out_dir, ignore_errors=True)
    out_dir.mkdir(parents=True, exist_ok=True)

    cmd = [
        harbor_exe, "run",
        "-p", str(task_dir),
        "-a", agent,
        "-k", "1",
        "-o", str(out_dir),
        "--no-delete",
        "-y",
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=600)
    raw_log = (proc.stdout or "") + "\n" + (proc.stderr or "")
    (out_dir / f"{agent}_stdout.log").write_text(raw_log, encoding="utf-8")
    reward = _extract_reward(out_dir)
    return {
        "task": task_dir.name,
        "agent": agent,
        "returncode": proc.returncode,
        "reward": reward,
        "log_dir": str(out_dir),
    }
