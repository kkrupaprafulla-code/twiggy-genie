import math
from datetime import datetime
from fastapi import HTTPException

HIGH_VALUE_THRESHOLD = 2000.0

CITY_CENTERS = {
    "bengaluru": (12.9716, 77.5946),
    "hyderabad": (17.3850, 78.4867),
    "mumbai": (19.0760, 72.8777),
    "delhi": (28.6139, 77.2090),
    "pune": (18.5204, 73.8567),
    "chennai": (13.0827, 80.2707),
}

def haversine_km(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lng2 - lng1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.atan2(math.sqrt(a), math.sqrt(1 - a))

def estimate_eta_minutes(prep_minutes: int, city: str, r_lat: float, r_lng: float) -> int:
    u_lat, u_lng = CITY_CENTERS.get((city or "bengaluru").lower(), (12.9716, 77.5946))
    dist_km = haversine_km(u_lat, u_lng, r_lat or u_lat, r_lng or u_lng)
    travel_mins = min(35, max(5, round(dist_km * 3.0)))
    return int(prep_minutes or 15) + travel_mins

def check_diet_compatibility(user_diet: str, veg_type: str, jain_friendly: bool) -> None:
    diet = (user_diet or "nonveg").lower().strip()
    d_type = (veg_type or "nonveg").lower().strip()
    if diet == "jain" and not jain_friendly:
        raise HTTPException(400, "Guardrail blocked: dish is not Jain-friendly.")
    if diet == "veg" and d_type != "veg":
        raise HTTPException(400, f"Guardrail blocked: cannot add {d_type} dish for a vegetarian profile.")
    if diet == "eggetarian" and d_type not in ("veg", "eggetarian", "egg"):
        raise HTTPException(400, f"Guardrail blocked: cannot add {d_type} dish for an eggetarian profile.")

def check_allergens(user_allergens: list[str], dish_allergens: list[str]) -> None:
    user_set = {a.strip().lower() for a in (user_allergens or []) if a}
    dish_set = {a.strip().lower() for a in (dish_allergens or []) if a}
    overlap = sorted(user_set.intersection(dish_set))
    if overlap:
        raise HTTPException(400, f"Guardrail blocked: dish contains allergen(s): {', '.join(overlap)}.")

def check_restaurant_open(is_open: bool, name: str) -> None:
    if not is_open:
        raise HTTPException(400, f"Restaurant '{name}' is currently closed and cannot accept orders.")

def compute_order_status(placed_at: datetime, cancelled: bool) -> str:
    if cancelled:
        return "CANCELLED"
    elapsed = (datetime.utcnow() - placed_at).total_seconds()
    if elapsed < 30:
        return "PLACED"
    if elapsed < 60:
        return "ACCEPTED"
    if elapsed < 120:
        return "PREPARING"
    if elapsed < 180:
        return "OUT_FOR_DELIVERY"
    return "DELIVERED"
