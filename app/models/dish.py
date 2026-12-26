
from typing import List
from sqlmodel import SQLModel, Field
from sqlalchemy import Column, JSON


class Dish(SQLModel, table=True):
    id: str = Field(primary_key=True)
    restaurant_id: str = Field(
        foreign_key="restaurant.id",
        index=True
    )
    name: str
    veg_type: str
    jain_friendly: bool
    spice_level: int

    allergens: List[str] = Field(
        default_factory=list,
        sa_column=Column(JSON)
    )

    price: float
    prep_minutes: int
    rating: float
