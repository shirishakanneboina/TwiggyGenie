
import json
from pathlib import Path

from app.database import engine, create_db_and_tables
from app.models import Restaurant, Dish

from sqlmodel import Session, select


# Project folder
BASE_DIR = Path(__file__).resolve().parent.parent

# Dataset folder
DATASET_DIR = BASE_DIR / "dataset" / "twiggy_genie_v1"


def load_json(filename):
    file_path = DATASET_DIR / filename

    if not file_path.exists():
        raise FileNotFoundError(f"Dataset file not found: {file_path}")

    with open(file_path, "r", encoding="utf-8") as file:
        return json.load(file)


def seed_database():
    restaurants_data = load_json("restaurants.json")
    dishes_data = load_json("dishes.json")

    create_db_and_tables()

    with Session(engine) as session:
        if len(session.exec(select(Dish.id)).all()) >= len(dishes_data):
            return

        # Import restaurants
        for item in restaurants_data:
            existing = session.get(Restaurant, item["id"])

            if not existing:
                session.add(Restaurant(**item))

        session.commit()

        # Import dishes
        for item in dishes_data:
            existing = session.get(Dish, item["id"])

            if not existing:
                session.add(Dish(**item))

        session.commit()

        # Verify database records
        restaurants = session.exec(
            select(Restaurant)
        ).all()

        dishes = session.exec(
            select(Dish)
        ).all()

        print("Database import completed!")
        print(f"Restaurants imported: {len(restaurants)}")
        print(f"Dishes imported: {len(dishes)}")


if __name__ == "__main__":
    seed_database()
