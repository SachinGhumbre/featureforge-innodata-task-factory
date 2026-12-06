#!/usr/bin/env bash
set -uo pipefail
mkdir -p /logs/verifier
cd /app
python - << 'PYEOF'
import json, subprocess, sys
from pathlib import Path

f2p = json.loads(Path('/tests/fail_to_pass.json').read_text())
p2p = json.loads(Path('/tests/pass_to_pass.json').read_text())

def run_nodes(nodes, extra_args=None):
    if not nodes:
        return 0
    cmd = [sys.executable, '-m', 'pytest', '-q', '--tb=short']
    if extra_args:
        cmd.extend(extra_args)
    else:
        cmd.extend(nodes)
    proc = subprocess.run(cmd, capture_output=True, text=True)
    print(proc.stdout)
    if proc.stderr:
        print(proc.stderr)
    passed = 0
    for line in proc.stdout.splitlines():
        if ' passed' in line:
            for part in line.split():
                if part.isdigit():
                    passed = int(part)
                    break
    return passed if proc.returncode == 0 else min(passed, len(nodes) - 1)

# 1. Run regression suite (pass_to_pass)
reg_proc = subprocess.run([sys.executable, '-m', 'pytest', '-q', 'tests/'], capture_output=True, text=True)
print('=== REGRESSION ===')
print(reg_proc.stdout)
if reg_proc.stderr:
    print(reg_proc.stderr)
reg_ok = (reg_proc.returncode == 0)

# 2. Run new feature tests (fail_to_pass)
feat_proc = subprocess.run([sys.executable, '-m', 'pytest', '-v', '/tests/test_feature_config_defaults_precedence.py'], capture_output=True, text=True)
print('=== FEATURE ===')
print(feat_proc.stdout)
if feat_proc.stderr:
    print(feat_proc.stderr)
feat_passed = 0
for line in feat_proc.stdout.splitlines():
    if ' PASSED' in line:
        feat_passed += 1
feat_total = len(f2p)

if not reg_ok:
    reward = 0.0
elif feat_total > 0 and feat_passed >= feat_total:
    reward = 1.0
elif feat_total > 0:
    reward = round(feat_passed / feat_total, 4)
else:
    reward = 0.0

Path('/logs/verifier/reward.txt').write_text(f'{reward}\n', encoding='utf-8')
print(f'REWARD={reward} (reg_ok={reg_ok}, feat={feat_passed}/{feat_total})')
PYEOF
