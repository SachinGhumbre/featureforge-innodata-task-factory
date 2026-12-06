# FeatureForge — 4-Minute Live Demo Walkthrough Script

1. **0:00–0:45 | Problem & Architecture:** Show `README.md` and `docs/TECHNICAL_EXPLANATION.md` Mermaid diagram — explain why `FeatureForge` separates `RepoAnalyzer`, 5-axis `DiversityPlanner`, `SpecArchitect` (with Anti-Leakage Linter), isolated `git worktree` `Builder`, and `HarborPackager` (`harbor==0.25.*`).
2. **0:45–1:45 | Factory Execution:** Run `pytest tests/ -v` and `featureforge run` in terminal — highlight clean checkout of `pallets/click` at the pinned 40-char `base_commit`, AST capability mapping, and automated generation of all 5 orthogonal task packages in `outputs/tasks/`.
3. **1:45–3:00 | 3-Gate Harbor Validation:** Show `reports/validation_report.md` and run live `harbor run ... -a nop` (`reward = 0.0`) and `harbor run ... -a oracle` (`reward = 1.0`) alongside the Mutation Testing Kill Rate.
4. **3:00–3:45 | Diversity & Extensibility:** Inspect `reports/diversity_matrix.json` (`mean_file_jaccard_distance = 1.0`) and `src/featureforge/adapters/base.py` showing clean extensibility to `zod` and `jsoncpp`.
