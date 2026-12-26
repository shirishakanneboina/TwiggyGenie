
from sqlmodel import SQLModel, Field


class Restaurant(SQLModel, table=True):
    id: str = Field(primary_key=True)
    name: str
    city: str = Field(index=True)
    cuisine: str
    description: str = ""
    lat: float
    lng: float
    rating: float
    open_hours: str
    is_open: bool
    price_band: int
