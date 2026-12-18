def calculate_production_metrics(
    planned: float, actual: float, good: float, defective: float
) -> dict[str, float]:
    achievement = round((actual / planned) * 100.0, 2) if planned > 0 else 0.0
    defect_rate = round((defective / actual) * 100.0, 2) if actual > 0 else 0.0
    yield_pct = round((good / actual) * 100.0, 2) if actual > 0 else 0.0
    return {
        "production_achievement_pct": achievement,
        "defect_rate_pct": defect_rate,
        "yield_pct": yield_pct,
    }


def calculate_available_stock(total_stock: float, allocated_stock: float) -> float:
    return max(0.0, round(total_stock - allocated_stock, 2))


def is_low_stock(total_stock: float, allocated_stock: float, minimum_stock: float) -> bool:
    return calculate_available_stock(total_stock, allocated_stock) <= minimum_stock
