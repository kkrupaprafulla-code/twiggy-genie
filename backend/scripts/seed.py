import json
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parent.parent))

from app.db import Base, engine, SessionLocal
from app.models import Restaurant, Dish

DATA_DIR = Path(__file__).resolve().parent.parent / "data" / "twiggy_genie_v1"

def seed():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        restaurants = json.loads((DATA_DIR / "restaurants.json").read_text(encoding="utf-8"))
        dishes = json.loads((DATA_DIR / "dishes.json").read_text(encoding="utf-8"))

        for r in restaurants:
            db.merge(Restaurant(
                id=r["id"],
                name=r["name"],
                city=r["city"],
                cuisine=r["cuisine"],
                description=r.get("description", ""),
                lat=r.get("lat", 0.0),
                lng=r.get("lng", 0.0),
                rating=r.get("rating", 4.0),
                open_hours=r.get("open_hours", "10:00-23:00"),
                is_open=bool(r.get("is_open", True)),
                price_band=r.get("price_band", 2),
            ))
        db.commit()

        for d in dishes:
            db.merge(Dish(
                id=d["id"],
                restaurant_id=d["restaurant_id"],
                name=d["name"],
                veg_type=d["veg_type"],
                jain_friendly=bool(d.get("jain_friendly", False)),
                spice_level=int(d.get("spice_level", 2)),
                allergens=d.get("allergens", []),
                price=float(d["price"]),
                prep_minutes=int(d.get("prep_minutes", 15)),
                rating=float(d.get("rating", 4.0)),
            ))
        db.commit()

        print(f"Seeded {len(restaurants)} restaurants and {len(dishes)} dishes.")
    finally:
        db.close()

if __name__ == "__main__":
    seed()
