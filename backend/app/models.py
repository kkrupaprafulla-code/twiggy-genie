from datetime import datetime
from sqlalchemy import Column, Integer, String, Float, Boolean, DateTime, JSON, ForeignKey
from sqlalchemy.orm import relationship
from .db import Base

class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True, index=True)
    email = Column(String, unique=True, index=True, nullable=False)
    password_hash = Column(String, nullable=False)
    city = Column(String, default="Bengaluru")
    address = Column(String, default="Default Address")
    diet = Column(String, default="veg")
    allergens = Column(JSON, default=list)
    budget = Column(Integer, default=500)

class Restaurant(Base):
    __tablename__ = "restaurants"
    id = Column(String, primary_key=True, index=True)
    name = Column(String, nullable=False)
    city = Column(String, index=True)
    cuisine = Column(String, index=True)
    description = Column(String, default="")
    lat = Column(Float, default=0.0)
    lng = Column(Float, default=0.0)
    rating = Column(Float, default=4.0)
    open_hours = Column(String, default="10:00-23:00")
    is_open = Column(Boolean, default=True)
    price_band = Column(Integer, default=2)
    dishes = relationship("Dish", back_populates="restaurant")

class Dish(Base):
    __tablename__ = "dishes"
    id = Column(String, primary_key=True, index=True)
    restaurant_id = Column(String, ForeignKey("restaurants.id"), index=True)
    name = Column(String, nullable=False)
    veg_type = Column(String, nullable=False)
    jain_friendly = Column(Boolean, default=False)
    spice_level = Column(Integer, default=2)
    allergens = Column(JSON, default=list)
    price = Column(Float, nullable=False)
    prep_minutes = Column(Integer, default=15)
    rating = Column(Float, default=4.0)
    restaurant = relationship("Restaurant", back_populates="dishes")

class CartItem(Base):
    __tablename__ = "cart_items"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), index=True)
    restaurant_id = Column(String, ForeignKey("restaurants.id"))
    dish_id = Column(String, ForeignKey("dishes.id"))
    quantity = Column(Integer, default=1)

class OrderConfirmation(Base):
    __tablename__ = "order_confirmations"
    id = Column(String, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), index=True)
    total_amount = Column(Float, nullable=False)
    requires_high_value_ack = Column(Boolean, default=False)
    high_value_acknowledged = Column(Boolean, default=False)
    expires_at = Column(DateTime, nullable=False)
    used = Column(Boolean, default=False)

class Order(Base):
    __tablename__ = "orders"
    id = Column(String, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), index=True)
    restaurant_id = Column(String, ForeignKey("restaurants.id"))
    items = Column(JSON, nullable=False)
    total_amount = Column(Float, nullable=False)
    cancelled = Column(Boolean, default=False)
    placed_at = Column(DateTime, default=datetime.utcnow)
