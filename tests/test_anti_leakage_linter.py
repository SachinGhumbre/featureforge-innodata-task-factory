from featureforge.pipeline.spec_gen import lint_instruction


def test_anti_leakage_linter_blocks_hidden_internals():
    clean = "# Feature Spec\n\n" + ("Implement DurationParamType cleanly. " * 10)
    assert lint_instruction(clean) == []

    leaky = clean + "\nMake sure test_feature_duration.py and fail_to_pass.json pass via solve.sh."
    violations = lint_instruction(leaky)
    assert len(violations) >= 3
