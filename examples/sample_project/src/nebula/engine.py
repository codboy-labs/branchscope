def thrust(mass: float, fuel: float) -> float:
    if mass <= 0:
        raise ValueError("mass must be positive")
    return fuel / mass
