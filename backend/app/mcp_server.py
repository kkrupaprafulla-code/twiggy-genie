import contextvars
from typing import Optional

from mcp.server.fastmcp import FastMCP
from .db import SessionLocal
from .auth import get_user_from_token
from .commerce import (
    search_restaurants_service,
    get_menu_service,
    add_to_cart_service,
    view_cart_service,
    preview_order_service,
    place_order_service,
    track_order_service,
    cancel_order_service,
)

# Holds the authenticated bearer token for the current /mcp request
current_token: contextvars.ContextVar[Optional[str]] = contextvars.ContextVar("current_token", default=None)

mcp = FastMCP("Twiggy Genie MCP", stateless_http=True)

def _with_user(fn):
    token = current_token.get()
    if not token:
        raise ValueError("Unauthorized: missing Bearer token in Authorization header.")
    db = SessionLocal()
    try:
        user = get_user_from_token(token, db)
        return fn(db, user)
    finally:
        db.close()

@mcp.tool()
def search_restaurants(
    city: Optional[str] = None,
    cuisine: Optional[str] = None,
    max_eta_minutes: Optional[int] = None,
    only_open: bool = True,
    limit: int = 10,
) -> list[dict]:
    """Search open restaurants filtered by city, cuisine, and max ETA in minutes."""
    return _with_user(lambda db, user: search_restaurants_service(
        db, user, city=city, cuisine=cuisine, max_eta_minutes=max_eta_minutes, only_open=only_open, limit=limit
    ))

@mcp.tool()
def get_menu(
    restaurant_id: str,
    max_price: Optional[float] = None,
    max_spice: Optional[int] = None,
) -> dict:
    """Get a restaurant's menu filtered by user diet, allergens, max price, and max spice level (0-5)."""
    return _with_user(lambda db, user: get_menu_service(
        db, user, restaurant_id=restaurant_id, max_price=max_price, max_spice=max_spice, respect_profile=True
    ))

@mcp.tool()
def add_to_cart(dish_id: str, quantity: int = 1) -> dict:
    """Add a dish to the authenticated user's cart. Enforces diet, allergen, and open-restaurant guardrails."""
    return _with_user(lambda db, user: add_to_cart_service(db, user, dish_id=dish_id, quantity=quantity))

@mcp.tool()
def view_cart() -> dict:
    """View all items currently in the authenticated user's cart and the total amount."""
    return _with_user(lambda db, user: view_cart_service(db, user))

@mcp.tool()
def preview_order() -> dict:
    """Preview the current cart and generate a one-time confirmation_id required to place the order."""
    return _with_user(lambda db, user: preview_order_service(db, user))

@mcp.tool()
def place_order(confirmation_id: str, confirm_high_value: bool = False) -> dict:
    """Place an order using a valid confirmation_id from preview_order. Orders over INR 2000 require confirm_high_value=True."""
    return _with_user(lambda db, user: place_order_service(
        db, user, confirmation_id=confirmation_id, confirm_high_value=confirm_high_value
    ))

@mcp.tool()
def track_order(order_id: str) -> dict:
    """Track the live status of an order belonging to the authenticated user."""
    return _with_user(lambda db, user: track_order_service(db, user, order_id=order_id))

@mcp.tool()
def cancel_order(order_id: str) -> dict:
    """Cancel an order belonging to the authenticated user if it is not yet out for delivery or delivered."""
    return _with_user(lambda db, user: cancel_order_service(db, user, order_id=order_id))
