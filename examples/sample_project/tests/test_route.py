from nebula.route import estimate_burn


def test_estimate_burn() -> None:
    assert estimate_burn(10, 20, 2) == 4
