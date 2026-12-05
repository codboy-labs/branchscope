from .engine import thrust


def estimate_burn(mass: float, fuel: float, seconds: float) -> float:
    return thrust(mass, fuel) * seconds
