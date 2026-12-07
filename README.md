# FeatureForge — Automated Coding Task Factory (Harbor 0.25.x)

**Innodata AI Hackathon — Track 1 (Challenge 01: Coding Task Factory)**  
*Repeatable, clean-room synthesis and 3-gate verification of orthogonal feature-development benchmarks for `harbor==0.25.*`.*

---

## 1. Problem Statement

Evaluating autonomous coding agents reliably is bottlenecked by three industry-wide failures:
1. **Benchmark Saturation & Data Contamination:** Static public bug-fix benchmarks leak into pre-training corpora, inflating scores without measuring true feature-engineering capability.
2. **Manual Authoring Bottleneck:** Hand-crafting Dockerized, offline-safe feature tasks with unambiguous specifications, clean reference diffs, and non-leaky tests takes days per task and does not scale.
3. **Unverified Test Rigor:** Without automated `nop`/`oracle` gating and mutation testing, weak test suites allow broken, partial, or trivial patches to pass — invalidating evaluation results.

---

## 2. Solution

**FeatureForge** (`featureforge`) is an automated, configuration-driven **Coding Task Factory** that starts from an unmodified open-source repository (`pallets/click` at a pinned 40-character commit SHA `934813e4d421071a1b3db3973c02fe2721359a6e`) and deterministically produces **5 substantively distinct, Harbor 0.25.x–compliant feature-development tasks** across **5 orthogonal behavioral axes**:

- **Clean-Room Isolation:** Every task is synthesized, diffed (`git diff src/`), and tested inside its own detached `git worktree` so the base repository remains untouched and reference patches never modify test files.
- **Zero-Leakage Specifications:** An automated **Anti-Leakage Linter** blocks any mention of test filenames, `fail_to_pass.json`, `solve.sh`, `fix.patch`, or `/logs/verifier/reward.txt` from `instruction.md`.
- **100% Orthogonal Diversity:** Targets 5 disjoint modules (`types.py`, `core.py`, `formatting.py`, `decorators.py`, `shell_completion.py`), achieving **`1.00` mean file & symbol Jaccard distance**.
- **3-Gate Automated Verification:** Every packaged task must pass **Harbor `nop` (`0.0`)**, **Harbor `oracle` (`1.0`)**, and **AST/Logic Mutation Testing (`15/15` mutants killed, `100.0%`)**.

---

## 3. Enterprise System Architecture

```mermaid
flowchart TB
  subgraph INPUT["1. Source & Governance Input"]
    REPO["pallets/click @ 8.1.8 (Pinned 40-char SHA)"]
    CFG["FactoryConfig & LlmClient (Gemini / Deterministic AST)"]
  end

  subgraph FACTORY["2. FeatureForge 5-Stage Factory Pipeline"]
    S1["Stage 1: RepoAnalyzer (Clean Checkout, Baseline pytest, AST Capability Map)"]
    S2["Stage 2: DiversityPlanner (5 Orthogonal Axes + Upstream Novelty Check)"]
    S3["Stage 3: SpecArchitect (instruction.md + Anti-Leakage Linter)"]
    S4["Stage 4: Patch & Test Builder (Isolated git worktree + 3-Retry Self-Healing)"]
    S5["Stage 5: HarborPackager (Harbor 0.25.x task.toml, Dockerfile, solve.sh, test.sh)"]
    S1 --> S2 --> S3 --> S4 --> S5
  end

  subgraph ADAPTER["3. Extensible Adapter Layer"]
    BASE["RepoAdapter Interface (base.py)"]
    CLICK["ClickAdapter (Python + pytest)"]
    FUTURE["Future Adapters: colinhacks/zod (TS) · jsoncpp (C++)"]
    BASE --- CLICK
    BASE -.-> FUTURE
  end

  subgraph GATES["4. Automated 3-Gate Verification & Reporting"]
    G1["Gate 1: Harbor nop Agent (Must Score 0.0)"]
    G2["Gate 2: Harbor oracle Agent (Must Score 1.0)"]
    G3["Gate 3: AST/Logic Mutation Tester (15/15 Mutants Killed)"]
    DIV["Diversity Scorer (Pairwise File & Symbol Jaccard Matrix)"]
    REP["Reports: validation_report.md · metrics.json · harbor_logs/"]
    G1 --> REP
    G2 --> REP
    G3 --> REP
    DIV --> REP
  end

  REPO --> S1
  CFG --> FACTORY
  ADAPTER --> FACTORY
  S5 --> G1
  S5 --> G2
  S5 --> G3
  S5 --> DIV
```

---

## 4. End-to-End Task Synthesis & Verification Sequence

```mermaid
sequenceDiagram
  autonumber
  actor Judge as Judge / Engineer
  participant CLI as featureforge CLI
  participant ANA as RepoAnalyzer
  participant PLN as DiversityPlanner
  participant SPC as SpecArchitect & Linter
  participant BLD as Worktree Builder
  participant PKG as HarborPackager
  participant HRB as Harbor 0.25.0 (Docker)
  participant MUT as MutationTester

  Judge->>CLI: featureforge run
  CLI->>ANA: Clone pallets/click & checkout base_commit
  ANA->>ANA: Run baseline pytest (628 tests) + build AST map
  ANA-->>CLI: RepoSnapshot (40-char SHA + pass_to_pass.json)

  CLI->>PLN: Plan 5 orthogonal feature axes
  PLN->>PLN: Verify feature symbols absent at base_commit
  PLN-->>CLI: 5 disjoint feature specs

  loop For each of 5 orthogonal tasks
    CLI->>SPC: Generate instruction.md
    SPC->>SPC: Run Anti-Leakage Linter (0 violations)
    CLI->>BLD: Create isolated git worktree
    BLD->>BLD: Verify new feature tests FAIL pre-patch
    BLD->>BLD: Apply source changes & extract git diff src/
    BLD->>BLD: Verify feature + 628 regression tests PASS (max 3 retries)
    CLI->>PKG: Emit Harbor 0.25.0 package under outputs/tasks/
  end

  loop For each packaged task
    CLI->>HRB: harbor run -a nop -k 1 -y
    HRB-->>CLI: reward.txt = 0.0
    CLI->>HRB: harbor run -a oracle -k 1 -y
    HRB-->>CLI: reward.txt = 1.0
    CLI->>MUT: Inject 3 AST/logic mutants into fix.patch
    MUT-->>CLI: 3/3 mutants killed (100.0%)
  end

  CLI-->>Judge: Write validation_report.md, metrics.json & diversity_matrix.json
```

---

## 5. 3-Gate Harbor Reward Decision Flow

```mermaid
flowchart LR
  START["Execute /tests/test.sh inside Harbor Container"] --> REG["Run Full Click Regression Suite (pytest tests/)"]
  REG -->|"Any Regression Fails"| R0["Write 0.0 to /logs/verifier/reward.txt"]
  REG -->|"All 628 Regression Pass"| FEAT["Run Feature Suite (pytest /tests/test_feature_*.py)"]
  FEAT -->|"0 Feature Tests Pass"| R0
  FEAT -->|"Partial Feature Pass"| RP["Write passed_feature / total_feature"]
  FEAT -->|"All Feature Tests Pass"| R1["Write 1.0 to /logs/verifier/reward.txt"]
```

---

## 6. Verified 5-Task Output & Results

| Task Package | Behavioral Axis & Module | Harbor `nop` | Harbor `oracle` | Mutation Kill Rate |
| :--- | :--- | :---: | :---: | :---: |
| `outputs/tasks/click-task-01-duration-param-type` | Axis 1: Parameter Types (`src/click/types.py`) | **`0.0`** | **`1.0`** | **`3/3` (100.0%)** |
| `outputs/tasks/click-task-02-group-lifecycle-hooks` | Axis 2: Dispatch Hooks (`src/click/core.py`) | **`0.0`** | **`1.0`** | **`3/3` (100.0%)** |
| `outputs/tasks/click-task-03-structured-help-schema` | Axis 3: Help Schema (`src/click/formatting.py`) | **`0.0`** | **`1.0`** | **`3/3` (100.0%)** |
| `outputs/tasks/click-task-04-config-defaults-precedence` | Axis 4: Config Precedence (`src/click/decorators.py`) | **`0.0`** | **`1.0`** | **`3/3` (100.0%)** |
| `outputs/tasks/click-task-05-shell-completion-matching` | Axis 5: Shell Completion (`src/click/shell_completion.py`) | **`0.0`** | **`1.0`** | **`3/3` (100.0%)** |

- **Pinned `base_commit`:** `934813e4d421071a1b3db3973c02fe2721359a6e` (`pallets/click` `8.1.8`)
- **Mean Pairwise File & Symbol Jaccard Distance:** **`1.00`**

---

## 7. Quickstart & Judge Testing Instructions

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
# Full run: synthesizes 5 tasks + 10 Harbor Docker runs (nop & oracle) + 15 mutation tests (~6-7 min; prints live progress bar & ETA)
featureforge run

# Fast local mode: synthesizes 5 tasks + mutation tests without Docker Harbor runs (~45 sec)
featureforge run --skip-harbor
```
*A live progress bar (`[########----------------] 32% | Elapsed | Est. Remaining`) and 5-second heartbeat timer display real-time progress during Docker image builds and test runs.*

### 4. Validate Any Task Directly with Harbor & View Reports
```bash
harbor run -p outputs/tasks/click-task-01-duration-param-type -a nop -k 1 -o reports/harbor_logs/manual_nop --no-delete -y
harbor run -p outputs/tasks/click-task-01-duration-param-type -a oracle -k 1 -o reports/harbor_logs/manual_oracle --no-delete -y
featureforge report
```
