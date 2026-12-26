import uuid
from datetime import datetime, timedelta
from typing import Optional

from fastapi import HTTPException
from sqlalchemy.orm import Session

from .models import User, Restaurant, Dish, CartItem, OrderConfirmation, Order
from .guardrails import (
    HIGH_VALUE_THRESHOLD,
    check_allergens,
    check_diet_compatibility,
    check_restaurant_open,
    compute_order_status,
    estimate_eta_minutes,
)

def search_restaurants_service(
    db: Session,
    user: User,
    city: Optional[str] = None,
    cuisine: Optional[str] = None,
    max_eta_minutes: Optional[int] = None,
    only_open: bool = True,
    limit: int = 10,
) -> list[dict]:
    q = db.query(Restaurant)
    target_city = city or user.city
    if target_city:
        q = q.filter(Restaurant.city.ilike(target_city))
    if cuisine:
        q = q.filter(Restaurant.cuisine.ilike(f"%{cuisine}%"))
    if only_open:
        q = q.filter(Restaurant.is_open == True)

    results = []
    for r in q.all():
        eta = estimate_eta_minutes(15, user.city, r.lat, r.lng)
        if max_eta_minutes is not None and eta > max_eta_minutes:
            continue
        results.append({
            "id": r.id,
            "name": r.name,
            "city": r.city,
            "cuisine": r.cuisine,
            "rating": r.rating,
            "is_open": r.is_open,
            "open_hours": r.open_hours,
            "price_band": r.price_band,
            "estimated_eta_minutes": eta,
            "description": r.description,
        })
    results.sort(key=lambda x: (-x["rating"], x["estimated_eta_minutes"]))
    return results[:limit]

def get_menu_service(
    db: Session,
    user: User,
    restaurant_id: str,
    max_price: Optional[float] = None,
    max_spice: Optional[int] = None,
    respect_profile: bool = True,
) -> dict:
    r = db.query(Restaurant).filter(Restaurant.id == restaurant_id).first()
    if not r:
        raise HTTPException(404, f"Restaurant '{restaurant_id}' not found.")

    q = db.query(Dish).filter(Dish.restaurant_id == restaurant_id)
    if max_price is not None:
        q = q.filter(Dish.price <= max_price)
    if max_spice is not None:
        q = q.filter(Dish.spice_level <= max_spice)

    dishes = []
    user_allergens = {a.strip().lower() for a in (user.allergens or []) if a}
    for d in q.all():
        if respect_profile:
            try:
                check_diet_compatibility(user.diet, d.veg_type, d.jain_friendly)
                check_allergens(list(user_allergens), d.allergens or [])
            except HTTPException:
                continue
        eta = estimate_eta_minutes(d.prep_minutes, user.city, r.lat, r.lng)
        dishes.append({
            "id": d.id,
            "name": d.name,
            "price": d.price,
            "veg_type": d.veg_type,
            "jain_friendly": d.jain_friendly,
            "spice_level": d.spice_level,
            "allergens": d.allergens or [],
            "prep_minutes": d.prep_minutes,
            "estimated_eta_minutes": eta,
            "rating": d.rating,
        })
    return {
        "restaurant_id": r.id,
        "restaurant_name": r.name,
        "is_open": r.is_open,
        "dishes": dishes,
    }

def add_to_cart_service(db: Session, user: User, dish_id: str, quantity: int = 1) -> dict:
    if quantity <= 0:
        raise HTTPException(400, "Quantity must be at least 1.")
    dish = db.query(Dish).filter(Dish.id == dish_id).first()
    if not dish:
        raise HTTPException(404, f"Dish '{dish_id}' not found.")
    restaurant = db.query(Restaurant).filter(Restaurant.id == dish.restaurant_id).first()
    check_restaurant_open(restaurant.is_open, restaurant.name)
    check_diet_compatibility(user.diet, dish.veg_type, dish.jain_friendly)
    check_allergens(user.allergens or [], dish.allergens or [])

    existing_items = db.query(CartItem).filter(CartItem.user_id == user.id).all()
    if existing_items and existing_items[0].restaurant_id != dish.restaurant_id:
        raise HTTPException(
            400,
            "Cart already contains items from another restaurant. Clear cart before switching.",
        )

    item = db.query(CartItem).filter(
        CartItem.user_id == user.id,
        CartItem.dish_id == dish.id,
    ).first()
    if item:
        item.quantity += quantity
    else:
        item = CartItem(
            user_id=user.id,
            restaurant_id=dish.restaurant_id,
            dish_id=dish.id,
            quantity=quantity,
        )
        db.add(item)
    db.commit()
    return view_cart_service(db, user)

def view_cart_service(db: Session, user: User) -> dict:
    rows = db.query(CartItem).filter(CartItem.user_id == user.id).all()
    items = []
    total = 0.0
    restaurant_name = None
    for row in rows:
        dish = db.query(Dish).filter(Dish.id == row.dish_id).first()
        rest = db.query(Restaurant).filter(Restaurant.id == row.restaurant_id).first()
        restaurant_name = rest.name if rest else None
        subtotal = round(dish.price * row.quantity, 2)
        total += subtotal
        items.append({
            "dish_id": dish.id,
            "name": dish.name,
            "unit_price": dish.price,
            "quantity": row.quantity,
            "subtotal": subtotal,
        })
    return {
        "restaurant_name": restaurant_name,
        "items": items,
        "total_amount": round(total, 2),
        "user_budget": user.budget,
        "over_budget": total > user.budget,
    }

def preview_order_service(db: Session, user: User) -> dict:
    cart = view_cart_service(db, user)
    if not cart["items"]:
        raise HTTPException(400, "Cart is empty. Add items before previewing an order.")

    conf_id = str(uuid.uuid4())
    requires_hv = cart["total_amount"] > HIGH_VALUE_THRESHOLD
    conf = OrderConfirmation(
        id=conf_id,
        user_id=user.id,
        total_amount=cart["total_amount"],
        requires_high_value_ack=requires_hv,
        high_value_acknowledged=False,
        expires_at=datetime.utcnow() + timedelta(minutes=10),
        used=False,
    )
    db.add(conf)
    db.commit()

    return {
        "confirmation_id": conf_id,
        "total_amount": cart["total_amount"],
        "items": cart["items"],
        "requires_high_value_confirmation": requires_hv,
        "message": (
            f"Order exceeds ₹{int(HIGH_VALUE_THRESHOLD)}. User must explicitly confirm high-value order."
            if requires_hv
            else "Review your order and call place_order with confirmation_id to complete."
        ),
    }

def place_order_service(
    db: Session,
    user: User,
    confirmation_id: str,
    confirm_high_value: bool = False,
) -> dict:
    conf = db.query(OrderConfirmation).filter(
        OrderConfirmation.id == confirmation_id,
        OrderConfirmation.user_id == user.id,
    ).first()
    if not conf:
        raise HTTPException(400, "Invalid confirmation_id. Call preview_order first.")
    if conf.used:
        raise HTTPException(400, "This confirmation_id has already been used.")
    if datetime.utcnow() > conf.expires_at:
        raise HTTPException(400, "confirmation_id expired. Call preview_order again.")
    if conf.requires_high_value_ack and not confirm_high_value:
        raise HTTPException(
            400,
            f"Order total ₹{conf.total_amount} exceeds ₹{int(HIGH_VALUE_THRESHOLD)}. "
            "Pass confirm_high_value=true after explicit user confirmation.",
        )

    cart_rows = db.query(CartItem).filter(CartItem.user_id == user.id).all()
    if not cart_rows:
        raise HTTPException(400, "Cart is empty.")

    order_items = []
    total = 0.0
    restaurant_id = cart_rows[0].restaurant_id
    for row in cart_rows:
        dish = db.query(Dish).filter(Dish.id == row.dish_id).first()
        rest = db.query(Restaurant).filter(Restaurant.id == row.restaurant_id).first()
        check_restaurant_open(rest.is_open, rest.name)
        check_diet_compatibility(user.diet, dish.veg_type, dish.jain_friendly)
        check_allergens(user.allergens or [], dish.allergens or [])
        sub = round(dish.price * row.quantity, 2)
        total += sub
        order_items.append({"dish_id": dish.id, "name": dish.name, "quantity": row.quantity, "subtotal": sub})

    order = Order(
        id=f"ORD-{uuid.uuid4().hex[:8].upper()}",
        user_id=user.id,
        restaurant_id=restaurant_id,
        items=order_items,
        total_amount=round(total, 2),
        cancelled=False,
        placed_at=datetime.utcnow(),
    )
    conf.used = True
    db.add(order)
    for row in cart_rows:
        db.delete(row)
    db.commit()
    db.refresh(order)

    return {
        "order_id": order.id,
        "status": compute_order_status(order.placed_at, order.cancelled),
        "total_amount": order.total_amount,
        "items": order.items,
    }

def track_order_service(db: Session, user: User, order_id: str) -> dict:
    order = db.query(Order).filter(Order.id == order_id, Order.user_id == user.id).first()
    if not order:
        raise HTTPException(404, f"Order '{order_id}' not found.")
    return {
        "order_id": order.id,
        "status": compute_order_status(order.placed_at, order.cancelled),
        "total_amount": order.total_amount,
        "items": order.items,
        "placed_at": order.placed_at.isoformat(),
    }

def cancel_order_service(db: Session, user: User, order_id: str) -> dict:
    order = db.query(Order).filter(Order.id == order_id, Order.user_id == user.id).first()
    if not order:
        raise HTTPException(404, f"Order '{order_id}' not found.")
    status = compute_order_status(order.placed_at, order.cancelled)
    if status in ("OUT_FOR_DELIVERY", "DELIVERED", "CANCELLED"):
        raise HTTPException(400, f"Cannot cancel order in status '{status}'.")
    order.cancelled = True
    db.commit()
    return {"order_id": order.id, "status": "CANCELLED"}
