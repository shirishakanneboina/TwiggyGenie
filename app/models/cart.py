
from datetime import datetime, timezone
from typing import Optional

from sqlmodel import SQLModel, Field


class Cart(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)

    user_id: int = Field(
        foreign_key="app_user.id",
        index=True
    )

    restaurant_id: str = Field(
        foreign_key="restaurant.id"
    )

    created_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )


class CartItem(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)

    cart_id: int = Field(
        foreign_key="cart.id",
        index=True
    )

    dish_id: str = Field(
        foreign_key="dish.id"
    )

    quantity: int = Field(default=1, ge=1)

    unit_price: float
