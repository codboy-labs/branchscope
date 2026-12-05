from nebula.engine import thrust


def test_thrust() -> None:
    assert thrust(10, 20) == 2
