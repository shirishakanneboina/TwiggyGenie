from datetime import datetime, timezone
from typing import List, Optional

from sqlmodel import SQLModel, Field
from sqlalchemy import Column, JSON


class User(SQLModel, table=True):
    __tablename__ = "app_user"

    id: Optional[int] = Field(default=None, primary_key=True)

    full_name: str
    email: str = Field(index=True, unique=True)
    password_hash: str

    city: str
    address: str = ""

    latitude: Optional[float] = None
    longitude: Optional[float] = None

    diet: str = "veg"

    allergens: List[str] = Field(
        default_factory=list,
        sa_column=Column(JSON)
    )

    default_budget: float = 500.0

    created_at: datetime = Field(
    default_factory=lambda: datetime.now(timezone.utc)
)
   