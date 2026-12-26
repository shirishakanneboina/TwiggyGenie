
import json
import os
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Depends, HTTPException, Request
from fastapi.responses import FileResponse, StreamingResponse
from pydantic import BaseModel, EmailStr, Field
from sqlmodel import Session, select

from app import genie
from app.api.cart_routes import router as cart_router
from app.api.order_routes import router as order_router
from app.database import get_session
from app.dependencies import get_current_user
from app.mcp_server import mcp
from app.models import User, Restaurant, Dish
from app.seed import seed_database
from app.services.auth_service import hash_password, verify_password
from app.services.eta_service import calculate_eta
from app.services.restaurant_service import search_restaurants, is_dish_safe
from app.services.token_service import create_access_token


mcp_app = mcp.streamable_http_app()


@asynccontextmanager
async def lifespan(app: FastAPI):
    seed_database()
    async with mcp.session_manager.run():
        yield


app = FastAPI(
    title="Twiggy Genie API",
    lifespan=lifespan
)

app.include_router(cart_router)
app.include_router(order_router)


class Login(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8)


class Signup(Login):
    full_name: str = "Guest"
    city: str = "Bengaluru"
    address: str = ""
    latitude: float | None = None
    longitude: float | None = None
    diet: str = "veg"
    allergens: list[str] = Field(default_factory=list)
    default_budget: float = 500


@app.post("/auth/register")
def register(
    body: Signup,
    session: Session = Depends(get_session)
):
    if session.exec(
        select(User).where(User.email == body.email)
    ).first():
        raise HTTPException(400, "Email already registered")

    local = session.exec(
        select(Restaurant).where(
            Restaurant.city.ilike(body.city.strip())
        )
    ).all()

    if not local:
        raise HTTPException(
            400,
            "We do not deliver to that city"
        )

    data = body.model_dump(exclude={"password"})

    if body.latitude is None or body.longitude is None:
        data["latitude"] = sum(r.lat for r in local) / len(local)
        data["longitude"] = sum(r.lng for r in local) / len(local)

    data["diet"] = body.diet.strip().lower()

    user = User(
        **data,
        password_hash=hash_password(body.password)
    )

    session.add(user)
    session.commit()
    session.refresh(user)

    return {
        "access_token": create_access_token(user.id)
    }


@app.post("/auth/login")
def login(
    body: Login,
    session: Session = Depends(get_session)
):
    user = session.exec(
        select(User).where(User.email == body.email)
    ).first()

    if not user or not verify_password(
        body.password,
        user.password_hash
    ):
        raise HTTPException(
            401,
            "Wrong email or password"
        )

    return {
        "access_token": create_access_token(user.id)
    }


def split(text: str):
    return [
        item.strip().lower()
        for item in (text or "").split(",")
        if item.strip()
    ]


def eta(user, restaurant, dish):
    result = calculate_eta(
        dish["prep_minutes"],
        restaurant.lat,
        restaurant.lng,
        user.latitude,
        user.longitude
    )
    return result["total_eta_minutes"]


@app.get("/restaurants/search")
def search(
    max_price: float | None = None,
    max_eta: int | None = None,
    cuisine: str | None = None,
    min_spice_level: int | None = None,
    diet: str = "",
    exclude_allergens: str = "",
    query: str = "",
    session: Session = Depends(get_session),
    user: User = Depends(get_current_user)
):
    found = []

    selected_diet = (diet or "").strip().lower()
    search_text = (query or "").strip().casefold()

    restricted_allergens = list(user.allergens or [])
    restricted_allergens.extend(
        split(exclude_allergens)
    )

    restaurants = search_restaurants(
        session,
        user.city,
        cuisine=cuisine,
        max_price=max_price,
        diet=selected_diet,
        min_spice_level=min_spice_level,
        allergens=restricted_allergens
    )

    for restaurant in restaurants:
        place = session.get(
            Restaurant,
            restaurant["id"]
        )

        if not place:
            continue

        for dish in restaurant["matching_dishes"]:
            dish_name = (
                dish.get("name") or ""
            ).strip().casefold()

            if search_text and search_text not in dish_name:
                continue

            price = float(dish.get("price", 0))

            if max_price is not None and price > max_price:
                continue

            minutes = eta(user, place, dish)

            if max_eta is not None and minutes > max_eta:
                continue

            found.append({
                "dish_id": dish["id"],
                "dish": dish["name"],
                "price": price,
                "restaurant_id": restaurant["id"],
                "restaurant": restaurant["name"],
                "eta_minutes": minutes,
                "rating": dish.get("rating", 0),
                "allergens": dish.get("allergens", []),
                "veg_type": dish.get("veg_type", "")
            })

    found.sort(
        key=lambda item: item["rating"],
        reverse=True
    )

    return found[:50]


@app.get("/restaurants/{restaurant_id}/menu")
def menu(
    restaurant_id: str,
    session: Session = Depends(get_session),
    user: User = Depends(get_current_user)
):
    place = session.get(
        Restaurant,
        restaurant_id
    )

    if not place:
        raise HTTPException(
            404,
            "Restaurant not found"
        )

    dishes = session.exec(
        select(Dish).where(
            Dish.restaurant_id == restaurant_id
        )
    ).all()

    return {
        "restaurant": place.name,
        "is_open": place.is_open,
        "dishes": [
            dish.model_dump(exclude={"restaurant_id"})
            for dish in dishes
            if is_dish_safe(
                dish,
                "",
                user.allergens or []
            )
        ]
    }


@app.get("/health")
def health():
    return {
        "status": "healthy"
    }


@app.get("/")
def home():
    return FileResponse(
        Path(__file__).parent / "static" / "index.html"
    )


class ChatRequest(BaseModel):
    messages: list[dict]


@app.post("/chat")
def chat(
    body: ChatRequest,
    request: Request,
    user: User = Depends(get_current_user)
):
    authorization = request.headers.get(
        "authorization",
        ""
    )

    if not authorization.startswith("Bearer "):
        raise HTTPException(
            401,
            "Missing authorization token"
        )

    token = authorization.split(" ", 1)[1]

    url = (
        f"http://127.0.0.1:"
        f"{os.getenv('PORT', '8000')}/mcp"
    )

    safe = [
        {
            "role": message["role"],
            "content": str(message["content"])
        }
        for message in body.messages
        if message.get("role") in ("user", "assistant")
    ]

    async def events():
        try:
            async for event in genie.chat(
                safe,
                token,
                url
            ):
                yield (
                    f"data: {json.dumps(event)}\n\n"
                )

        except Exception as error:
            print(
                "Genie error:",
                repr(error)
            )
            yield (
                f"data: {json.dumps({'text': 'Genie failed. Check the server logs.'})}\n\n"
            )

    return StreamingResponse(
        events(),
        media_type="text/event-stream"
    )


app.mount("/", mcp_app)
