from featureforge.pipeline.packager import compute_reward


def test_compute_reward_contract():
    # Any regression failure -> 0.0
    assert compute_reward(99, 100, 5, 5) == 0.0
    # All regression + all feature pass -> 1.0
    assert compute_reward(100, 100, 5, 5) == 1.0
    # Partial feature pass -> passed_feature / total_feature
    assert compute_reward(100, 100, 3, 5) == 0.6
    # Zero feature pass -> 0.0
    assert compute_reward(100, 100, 0, 5) == 0.0
