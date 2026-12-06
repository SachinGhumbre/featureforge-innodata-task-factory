"""Computes pairwise touched-file Jaccard distance & 5-axis diversity matrix."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any


def jaccard_distance(set_a: set[str], set_b: set[str]) -> float:
    if not set_a and not set_b:
        return 0.0
    union = set_a | set_b
    inter = set_a & set_b
    return round(1.0 - (len(inter) / len(union)), 4)


def compute_diversity_matrix(tasks_meta: list[dict[str, Any]], output_path: Path | None = None) -> dict[str, Any]:
    """Compute pairwise file/symbol Jaccard distances and 5-axis orthogonality summary."""
    n = len(tasks_meta)
    pairwise: list[dict[str, Any]] = []
    file_distances: list[float] = []
    symbol_distances: list[float] = []

    for i in range(n):
        for j in range(i + 1, n):
            a = tasks_meta[i]
            b = tasks_meta[j]
            fa = set(a.get("touched_files", []))
            fb = set(b.get("touched_files", []))
            sa = set(a.get("modified_symbols", []))
            sb = set(b.get("modified_symbols", []))
            fd = jaccard_distance(fa, fb)
            sd = jaccard_distance(sa, sb)
            file_distances.append(fd)
            symbol_distances.append(sd)
            pairwise.append({
                "task_a": a["slug"],
                "task_b": b["slug"],
                "file_jaccard_distance": fd,
                "symbol_jaccard_distance": sd,
            })

    axes = [t.get("axis", "") for t in tasks_meta]
    result = {
        "task_count": n,
        "distinct_axes": len(set(axes)),
        "axes": axes,
        "mean_file_jaccard_distance": round(sum(file_distances) / len(file_distances), 4) if file_distances else 0.0,
        "mean_symbol_jaccard_distance": round(sum(symbol_distances) / len(symbol_distances), 4) if symbol_distances else 0.0,
        "pairwise": pairwise,
    }
    if output_path is not None:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(json.dumps(result, indent=2), encoding="utf-8")
    return result
