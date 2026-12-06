"""Stage 3: SpecArchitect — Generates clean instruction.md specs & enforces Anti-Leakage Linter."""
from __future__ import annotations

import re
from typing import Any

from featureforge.llm_client import LlmClient

LEAKAGE_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("test_filename", re.compile(r"test_feature_[a-z0-9_]+\.py", re.I)),
    ("fail_to_pass", re.compile(r"fail_to_pass\.json", re.I)),
    ("pass_to_pass", re.compile(r"pass_to_pass\.json", re.I)),
    ("solve_script", re.compile(r"\bsolve\.sh\b", re.I)),
    ("test_script", re.compile(r"\btest\.sh\b", re.I)),
    ("fix_patch", re.compile(r"\bfix\.patch\b", re.I)),
    ("reward_file", re.compile(r"/logs/verifier|reward\.txt", re.I)),
]


def lint_instruction(text: str) -> list[str]:
    """Return list of leakage violations found in instruction.md; empty list means clean."""
    violations: list[str] = []
    for label, pat in LEAKAGE_PATTERNS:
        if pat.search(text or ""):
            violations.append(f"Anti-leakage violation ({label}): matched {pat.pattern}")
    if len((text or "").strip()) < 200:
        violations.append("Specification too short (<200 chars); must provide complete API & edge-case details.")
    return violations


def generate_instruction(spec: dict[str, Any], llm: LlmClient | None = None) -> str:
    """Render clean, unambiguous instruction.md and pass Anti-Leakage Linter."""
    base_md = (
        f"# Feature Specification: {spec['title']}\n\n"
        f"## 1. Motivation\n{spec['motivation']}\n\n"
        f"## 2. Public API & Signature Changes\n{spec['api_spec']}\n\n"
        f"## 3. Behavioral Rules & Edge Cases\n"
        + "\n".join(f"- {rule}" for rule in spec["rules"])
        + "\n\n## 4. Backward Compatibility & Constraints\n"
        f"{spec['compatibility']}\n"
    )
    if llm is not None and llm.gemini_key:
        refined = llm.generate(
            "Refine this developer feature specification for clarity and completeness. "
            "Do NOT mention any test filenames, pytest, solve.sh, reward.txt, or grading scripts.\n\n"
            + base_md,
            fallback=base_md,
        )
        if not lint_instruction(refined):
            return refined
    violations = lint_instruction(base_md)
    if violations:
        raise ValueError(f"Generated instruction failed anti-leakage linter: {violations}")
    return base_md
