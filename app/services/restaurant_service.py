
from typing import Optional
from sqlmodel import Session, select
from app.models import Restaurant, Dish


def normalize_type(value: str) -> str:
    value = (value or "").strip().lower().replace("_", "-").replace(" ", "-")

    if value in ["veg", "vegetarian"]:
        return "veg"

    if value in ["nonveg", "non-veg", "nonvegetarian", "non-vegetarian"]:
        return "nonveg"

    if value in ["egg", "eggetarian"]:
        return "egg"

    if value == "jain":
        return "jain"

    return value


def is_dish_safe(dish: Dish, diet: str = "", allergens: Optional[list[str]] = None) -> bool:
    diet = normalize_type(diet)
    dish_type = normalize_type(dish.veg_type)

    # Empty diet means show all food types
    if diet == "veg" and dish_type != "veg":
        return False

    if diet == "nonveg" and dish_type != "nonveg":
        return False

    if diet == "jain":
        if dish_type != "veg" or not dish.jain_friendly:
            return False

    if diet == "egg" and dish_type not in ["veg", "egg"]:
        return False

    dish_allergens = {
        str(x).strip().lower()
        for x in (dish.allergens or [])
    }

    restricted = {
        str(x).strip().lower()
        for x in (allergens or [])
    }

    if dish_allergens.intersection(restricted):
        return False

    return True


def search_restaurants(
    session: Session,
    city: str,
    cuisine: Optional[str] = None,
    min_rating: Optional[float] = None,
    max_price: Optional[float] = None,
    diet: str = "",
    allergens: Optional[list[str]] = None,
    min_spice_level: Optional[int] = None,
):
    allergens = allergens or []

    statement = select(Restaurant).where(
        Restaurant.city.ilike(city.strip()),
        Restaurant.is_open == True
    )

    if cuisine:
        statement = statement.where(
            Restaurant.cuisine.ilike(f"%{cuisine.strip()}%")
        )

    if min_rating is not None:
        statement = statement.where(Restaurant.rating >= min_rating)

    restaurants = session.exec(statement).all()
    results = []

    for restaurant in restaurants:
        dish_query = select(Dish).where(
            Dish.restaurant_id == restaurant.id
        )

        if max_price is not None:
            dish_query = dish_query.where(Dish.price <= max_price)

        if min_spice_level is not None:
            dish_query = dish_query.where(
                Dish.spice_level >= min_spice_level
            )

        dishes = session.exec(dish_query).all()

        safe_dishes = [
            d for d in dishes
            if is_dish_safe(d, diet, allergens)
        ]

        if safe_dishes:
            results.append({
                "id": restaurant.id,
                "name": restaurant.name,
                "city": restaurant.city,
                "cuisine": restaurant.cuisine,
                "rating": restaurant.rating,
                "is_open": restaurant.is_open,
                "matching_dishes": [
                    {
                        "id": d.id,
                        "name": d.name,
                        "price": d.price,
                        "veg_type": d.veg_type,
                        "jain_friendly": d.jain_friendly,
                        "spice_level": d.spice_level,
                        "allergens": d.allergens,
                        "rating": d.rating,
                        "prep_minutes": d.prep_minutes
                    }
                    for d in safe_dishes
                ]
            })

    return results
