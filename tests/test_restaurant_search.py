
from sqlmodel import Session

from app.database import engine
from app.services.restaurant_service import search_restaurants


def test_vegetarian_search_without_peanuts():

    with Session(engine) as session:

        results = search_restaurants(
            session=session,
            city="Bengaluru",
            diet="veg",
            allergens=["peanut"],
            max_price=300,
            min_spice_level=3
        )

        assert len(results) > 0

        for restaurant in results:
            for dish in restaurant["matching_dishes"]:

                assert dish["veg_type"] == "veg"
                assert dish["price"] <= 300
                assert dish["spice_level"] >= 3
                assert "peanut" not in [
                    a.lower() for a in (dish["allergens"] or [])
                ]

        print("\nSafe restaurants found:", len(results))

        for restaurant in results[:5]:
            print("\nRestaurant:", restaurant["name"])

            for dish in restaurant["matching_dishes"][:3]:
                print(
                    dish["name"],
                    "₹", dish["price"],
                    "Spice:", dish["spice_level"]
                )


if __name__ == "__main__":
    test_vegetarian_search_without_peanuts()
