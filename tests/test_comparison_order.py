from scripts.comparison_order import DEST, render


def test_displayed_comparisons_match_seed_records():
    assert DEST.read_text() == render()
