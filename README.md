# FeatureForge — Automated Coding Task Factory (Harbor 0.25.x)

**Track 1 — Challenge 01: Coding Task Factory (Innodata AI Hackathon)**

`FeatureForge` is an automated, repeatable coding task factory that transforms an unmodified open-source repository (`pallets/click` at a pinned 40-character commit SHA) into **5 substantively distinct, Harbor 0.25.x–compliant feature-development benchmark tasks**, validated across **3 automated gates** (`harbor nop = 0.0`, `harbor oracle = 1.0`, and AST/logic mutation testing).

---

## Architecture Overview

1. **Stage 1 — `RepoAnalyzer` (`src/featureforge/pipeline/analyzer.py`)**
   - Clones `pallets/click`, checks out the pinned `base_commit` release tag, verifies a clean working tree, records the 40-char SHA, runs baseline `pytest` (`pass_to_pass.json`), and builds a Python AST Capability Map (`reports/capability_map.json`).
2. **Stage 2 — `DiversityPlanner` (`src/featureforge/pipeline/planner.py`)**
   - Plans **5 orthogonal feature tasks** across 5 behavioral axes (Parameter Types, Lifecycle Hooks, Structured Formatting, Config Precedence, Shell Completion) and verifies upstream novelty at `base_commit`.
3. **Stage 3 — `SpecArchitect` + Anti-Leakage Linter (`src/featureforge/pipeline/spec_gen.py`)**
   - Generates unambiguous `instruction.md` files and rejects any leakage of test filenames, `fail_to_pass.json`, `solve.sh`, or `reward.txt`.
4. **Stage 4 — `PatchEngineer & TestEngineer` (`src/featureforge/pipeline/builder.py`)**
   - Works in isolated `git worktree` checkouts, verifies feature tests fail pre-patch, generates source-only `solution/fix.patch` + `tests/test_feature_*.py`, runs full regression + feature `pytest`, and logs retries to `reports/repair_trace.json`.
5. **Stage 5 — `HarborPackager` + 3-Gate Validator (`src/featureforge/pipeline/packager.py`, `src/featureforge/validation/`)**
   - Emits strict `harbor==0.25.*` task packages under `outputs/tasks/` and executes Harbor `nop` (`0.0`), Harbor `oracle` (`1.0`), AST/logic mutation testing, and pairwise Jaccard diversity scoring.

---

## Quickstart

### Prerequisites
- Python `>=3.11`
- Git
- Docker Desktop (running)
- `harbor==0.25.*`

### 1. Install
```bash
python -m venv .venv
# Windows: .\.venv\Scripts\activate
# Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
pip install -e .
```
*(Optional)* Copy `.env.example` to `.env` and set `GEMINI_API_KEY` to enable Gemini-assisted spec refinement with token/cost telemetry; when unset, FeatureForge runs deterministically using its AST synthesis engine.

### 2. Run FeatureForge Unit Tests
```bash
pytest tests/ -v
```

### 3. Generate All 5 Tasks & Run 3-Gate Validation
```bash
featureforge run
```

### 4. Validate Any Task Directly with Harbor
```bash
harbor run -p outputs/tasks/click-task-01-duration-param-type -a nop -k 1 -o reports/harbor_logs/manual_nop --no-delete -y
harbor run -p outputs/tasks/click-task-01-duration-param-type -a oracle -k 1 -o reports/harbor_logs/manual_oracle --no-delete -y
```
