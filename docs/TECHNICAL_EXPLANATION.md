# FeatureForge — Technical Explanation

## 1. System Architecture

```mermaid
flowchart LR
  A["Stage 1: RepoAnalyzer (Clean Git + AST Map + Baseline pytest)"] --> B["Stage 2: DiversityPlanner (5 Orthogonal Axes + Novelty Check)"]
  B --> C["Stage 3: SpecArchitect + Anti-Leakage Linter"]
  C --> D["Stage 4: Patch & Test Builder (Isolated git worktree + Repair Loop)"]
  D --> E["Stage 5: HarborPackager (harbor==0.25.*)"]
  E --> V1["Gate 1: Harbor nop (0.0)"]
  E --> V2["Gate 2: Harbor oracle (1.0)"]
  E --> V3["Gate 3: AST/Logic Mutation Testing"]
  V1 --> R["reports/validation_report.md + metrics.json + diversity_matrix.json"]
  V2 --> R
  V3 --> R
```

---

## 2. Key Design Decisions & Assumptions
- **Strict Clean-Room Isolation:** Every task is synthesized and tested inside its own `git worktree` (`git worktree add --detach`) so the base `pallets/click` checkout remains untouched.
- **Source-Only Patches (`solution/fix.patch`):** Patches are generated via `git diff src/` so reference solutions never leak or modify test files.
- **Anti-Leakage Linter:** `spec_gen.py` enforces regex guards preventing `instruction.md` from referencing `test_feature_*.py`, `fail_to_pass.json`, `pass_to_pass.json`, `solve.sh`, `test.sh`, `fix.patch`, or `/logs/verifier/reward.txt`.
- **Offline-Safe Verification:** Harbor Dockerfiles install `pallets/click` at the exact 40-char `base_commit` during image build; `test.sh` executes completely offline inside `/app`.
- **Provider-Agnostic LLM Telemetry:** `LlmClient` supports Google Gemini (`gemini-2.5-flash`) with token/cost tracking and deterministic AST-driven synthesis fallback when offline.

---

## 3. Meaningful Variation Strategy (5 Orthogonal Axes)
Rather than generating 5 variations of a single parameter or bug fix, `DiversityPlanner` enforces **5 disjoint behavioral axes** targeting **5 distinct modules** in `src/click/`:
1. **Axis 1 (`src/click/types.py`):** `DurationParamType` (`DURATION`) — value coercion, unit parsing, and range validation.
2. **Axis 2 (`src/click/core.py`):** `Group.before_invoke` / `Group.after_invoke` — command dispatch lifecycle hooks.
3. **Axis 3 (`src/click/formatting.py`):** `export_command_schema` / `HelpFormatter.write_structured_json` — machine-readable JSON introspection.
4. **Axis 4 (`src/click/decorators.py`):** `config_defaults` — layered CLI > envvar > `default_map` > config precedence.
5. **Axis 5 (`src/click/shell_completion.py`):** `match_completions` — configurable `prefix` / `substring` / `fuzzy` completion ranking.

This achieves **1.00 pairwise file Jaccard distance** and **1.00 pairwise symbol Jaccard distance** across all 10 task pairs.

---

## 4. Extensibility via `RepoAdapter` (`zod` & `jsoncpp`)
All repository-specific operations live behind `RepoAdapter` (`src/featureforge/adapters/base.py`):
- `build_capability_map(repo_path)`
- `run_test_suite(repo_path, test_targets)`
- `render_dockerfile(base_commit)`

Adding **`colinhacks/zod`** (TypeScript + `vitest`) or **`open-source-parsers/jsoncpp`** (C++ + `cmake`/`ctest`) requires implementing only a new adapter subclass without modifying `orchestrator.py`, `packager.py`, `harbor_runner.py`, or `diversity_scorer.py`.
