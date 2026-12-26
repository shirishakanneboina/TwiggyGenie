
from datetime import datetime, timezone
from typing import Optional

from sqlmodel import SQLModel, Field


class Order(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)

    user_id: int = Field(foreign_key="app_user.id", index=True)
    restaurant_id: str = Field(foreign_key="restaurant.id")

    total_price: float
    delivery_address: str

    customer_lat: float
    customer_lng: float

    status: str = Field(default="PLACED")

    created_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )


class OrderItem(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)

    order_id: int = Field(foreign_key="order.id", index=True)
    dish_id: str = Field(foreign_key="dish.id")

    dish_name: str
    quantity: int
    unit_price: float
    subtotal: float

class OrderConfirmation(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)

    user_id: int = Field(foreign_key="app_user.id", index=True)
    cart_id: int
    total_price: float

    status: str = Field(default="PENDING")

    created_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )
