"""Gate 3: Automated AST/Logic Mutation Testing for generated feature test suites."""
from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any


MUTATION_RULES: list[tuple[str, str, str]] = [
    ("invert_eq", " == ", " != "),
    ("flip_true", "return True", "return False"),
    ("flip_false", "return False", "return True"),
    ("weaken_is_none", "is None", "is not None"),
    ("weaken_not_none", "is not None", "is None"),
    ("flip_isinstance", "isinstance(", "not isinstance("),
    ("flip_callable", "callable(", "not callable("),
    ("flip_if_section", "if section else raw", "if not section else raw"),
    ("flip_in", " in ", " not in "),
]


def generate_patch_mutants(patch_text: str, max_mutants: int = 3) -> list[tuple[str, str]]:
    """Inject up to `max_mutants` logic mutations strictly into added (`+`) lines of a git diff."""
    lines = patch_text.splitlines(keepends=True)
    mutants: list[tuple[str, str]] = []
    seen_sigs: set[str] = set()

    for idx, line in enumerate(lines):
        if not line.startswith("+") or line.startswith("+++"):
            continue
        for rule_name, old_tok, new_tok in MUTATION_RULES:
            if old_tok in line:
                mutated_line = "+" + line[1:].replace(old_tok, new_tok, 1)
                sig = f"{idx}:{rule_name}"
                if sig in seen_sigs:
                    continue
                seen_sigs.add(sig)
                new_lines = list(lines)
                new_lines[idx] = mutated_line
                mutants.append((f"{rule_name}@line{idx + 1}", "".join(new_lines)))
                if len(mutants) >= max_mutants:
                    return mutants
    return mutants


def run_mutation_testing(
    repo_path: Path,
    base_commit: str,
    task_dir: Path,
    worktrees_dir: Path,
    max_mutants: int = 3,
) -> dict[str, Any]:
    """Apply mutated patches in an isolated git worktree and verify feature tests kill them."""
    patch_file = task_dir / "solution" / "fix.patch"
    patch_text = patch_file.read_text(encoding="utf-8")
    mutants = generate_patch_mutants(patch_text, max_mutants=max_mutants)
    test_files = list((task_dir / "tests").glob("test_feature_*.py"))

    wt_dir = worktrees_dir / f"mut_{task_dir.name}"
    if wt_dir.exists():
        subprocess.run(["git", "worktree", "remove", "--force", str(wt_dir)], cwd=str(repo_path), capture_output=True)
        shutil.rmtree(wt_dir, ignore_errors=True)

    subprocess.run(
        ["git", "worktree", "add", "--detach", str(wt_dir), base_commit],
        cwd=str(repo_path),
        check=True,
        capture_output=True,
    )

    results: list[dict[str, Any]] = []
    killed = 0
    try:
        for tf in test_files:
            shutil.copy2(tf, wt_dir / "tests" / tf.name)

        for m_name, m_patch in mutants:
            subprocess.run(["git", "checkout", "--", "."], cwd=str(wt_dir), check=True, capture_output=True)
            mp = wt_dir / "_mutant.patch"
            mp.write_text(m_patch, encoding="utf-8")
            ap = subprocess.run(["git", "apply", str(mp)], cwd=str(wt_dir), capture_output=True, text=True)
            mp.unlink(missing_ok=True)
            if ap.returncode != 0:
                results.append({"mutant": m_name, "killed": True, "reason": "patch_invalid_after_mutation"})
                killed += 1
                continue

            # Run feature test with PYTHONPATH=wt_dir/src so we test the mutated worktree directly
            env = dict(**__import__("os").environ, PYTHONPATH=str(wt_dir / "src"))
            proc = subprocess.run(
                [sys.executable, "-m", "pytest", "-q", *[str(wt_dir / "tests" / tf.name) for tf in test_files]],
                cwd=str(wt_dir),
                env=env,
                capture_output=True,
                text=True,
            )
            is_killed = proc.returncode != 0
            if is_killed:
                killed += 1
            results.append({"mutant": m_name, "killed": is_killed, "pytest_rc": proc.returncode})
    finally:
        subprocess.run(["git", "worktree", "remove", "--force", str(wt_dir)], cwd=str(repo_path), capture_output=True)
        shutil.rmtree(wt_dir, ignore_errors=True)

    total = len(results)
    kill_rate = round((killed / total) * 100.0, 1) if total else 0.0
    return {"task": task_dir.name, "mutants_total": total, "mutants_killed": killed, "kill_rate_pct": kill_rate, "details": results}
