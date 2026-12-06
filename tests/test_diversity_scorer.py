from featureforge.validation.diversity_scorer import compute_diversity_matrix, jaccard_distance


def test_jaccard_distance_and_matrix():
    assert jaccard_distance({"a.py"}, {"b.py"}) == 1.0
    assert jaccard_distance({"a.py"}, {"a.py"}) == 0.0
    mat = compute_diversity_matrix([
        {"slug": "t1", "axis": "Axis 1", "touched_files": ["src/click/types.py"], "modified_symbols": ["A"]},
        {"slug": "t2", "axis": "Axis 2", "touched_files": ["src/click/core.py"], "modified_symbols": ["B"]},
    ])
    assert mat["distinct_axes"] == 2
    assert mat["mean_file_jaccard_distance"] == 1.0
    assert mat["mean_symbol_jaccard_distance"] == 1.0
