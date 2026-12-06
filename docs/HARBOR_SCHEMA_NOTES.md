# Harbor 0.25.x Schema & Reward Notes

Verified against `harbor==0.25.0`:

## Task Directory Layout
Each generated task under `outputs/tasks/<slug>/` contains:
- `instruction.md`: Self-contained developer specification (checked by Anti-Leakage Linter).
- `task.toml`: `version = "1.0"` with `[metadata]` (`repo`, `base_commit` 40-char SHA, `license`, `category`, `difficulty`, `axis`), `[verifier]`, `[agent]`, and `[environment]` (`cpus`, `memory`, `storage`).
- `environment/Dockerfile`: Clones `pallets/click`, checks out `base_commit`, and runs `pip install -e . pytest`.
- `solution/fix.patch` + `solution/solve.sh`: Applies source-only diff (`git apply /solution/fix.patch`).
- `tests/test_feature_<slug>.py`, `tests/fail_to_pass.json`, `tests/pass_to_pass.json`, `tests/test.sh`: Writes exact float reward to `/logs/verifier/reward.txt`.

## Reward Formula (`tests/test.sh`)
- `0.0` if **any** regression (`pass_to_pass`) test fails.
- `1.0` if **all** regression tests AND **all** feature (`fail_to_pass`) tests pass.
- `passed_feature / total_feature` otherwise.
