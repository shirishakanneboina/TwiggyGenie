from sqlmodel import Session, select
from app.database import engine
from app.models import User, Dish, Restaurant

with Session(engine) as session:
    print("\n--- REGISTERED USERS ---")

    users = session.exec(select(User)).all()

    for user in users:
        print(
            "Email:", user.email,
            "| City:", user.city,
            "| Diet:", user.diet
        )

    print("\n--- BIRYANI RESULTS BY CITY ---")

    dishes = session.exec(
        select(Dish).where(Dish.name.ilike("%biryani%"))
    ).all()

    counts = {}

    for dish in dishes:
        restaurant = session.get(Restaurant, dish.restaurant_id)

        if restaurant and restaurant.is_open:
            city = restaurant.city
            counts[city] = counts.get(city, 0) + 1

    for city, count in counts.items():
        print(city, ":", count, "open Biryani dishes")