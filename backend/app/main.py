from typing import Optional
from contextlib import asynccontextmanager

from fastapi import FastAPI, Depends, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from sqlalchemy.orm import Session

from .db import Base, engine, get_db
from .auth import router as auth_router, get_current_user
from .models import User, CartItem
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
from .mcp_server import mcp, current_token

mcp_app = mcp.streamable_http_app()

@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    async with mcp_app.router.lifespan_context(mcp_app):
        yield

app = FastAPI(title="Twiggy Genie API", version="1.0.0", lifespan=lifespan)

@app.get("/")
def root():
    return {
        "service": "twiggy-genie",
        "status": "ok",
        "mcp": "/mcp",
        "eval_token": "/api/eval/token",
    }

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.middleware("http")
async def mcp_auth_middleware(request: Request, call_next):
    if request.url.path.startswith("/mcp"):
        auth_header = request.headers.get("authorization", "")
        if not auth_header.lower().startswith("bearer "):
            return JSONResponse(status_code=401, content={"detail": "Missing Bearer token for /mcp"})
        token = auth_header.split(" ", 1)[1].strip()
        ctx_tok = current_token.set(token)
        try:
            return await call_next(request)
        finally:
            current_token.reset(ctx_tok)
    return await call_next(request)

app.include_router(auth_router)

@app.get("/health")
def health():
    return {"status": "ok"}

@app.get("/api/restaurants")
def api_search_restaurants(
    city: Optional[str] = None,
    cuisine: Optional[str] = None,
    max_eta_minutes: Optional[int] = None,
    only_open: bool = True,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return search_restaurants_service(db, user, city, cuisine, max_eta_minutes, only_open)

@app.get("/api/restaurants/{restaurant_id}/menu")
def api_get_menu(
    restaurant_id: str,
    max_price: Optional[float] = None,
    max_spice: Optional[int] = None,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return get_menu_service(db, user, restaurant_id, max_price, max_spice)

class AddCartReq(BaseModel):
    dish_id: str
    quantity: int = 1

@app.post("/api/cart/items")
def api_add_to_cart(req: AddCartReq, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return add_to_cart_service(db, user, req.dish_id, req.quantity)

@app.get("/api/cart")
def api_view_cart(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return view_cart_service(db, user)

@app.delete("/api/cart")
def api_clear_cart(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    db.query(CartItem).filter(CartItem.user_id == user.id).delete()
    db.commit()
    return {"status": "cleared"}

@app.post("/api/orders/preview")
def api_preview_order(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return preview_order_service(db, user)

class PlaceOrderReq(BaseModel):
    confirmation_id: str
    confirm_high_value: bool = False

@app.post("/api/orders")
def api_place_order(req: PlaceOrderReq, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return place_order_service(db, user, req.confirmation_id, req.confirm_high_value)

@app.get("/api/orders/{order_id}")
def api_track_order(order_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return track_order_service(db, user, order_id)

@app.post("/api/orders/{order_id}/cancel")
def api_cancel_order(order_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return cancel_order_service(db, user, order_id)

from .agent import run_genie

class ChatReq(BaseModel):
    messages: list[dict]

@app.post("/api/chat")
def api_chat(req: ChatReq, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return run_genie(db, user, req.messages)
# Mount remote MCP server at /mcp
app.mount("/mcp", mcp_app)
