
from app.services.eta_service import (
    calculate_distance_km,
    calculate_eta
)


def test_distance_calculation():

    distance = calculate_distance_km(
        13.04221,
        77.61355,
        13.03500,
        77.60000
    )

    print("\nDistance:", distance, "km")

    assert distance > 0


def test_eta_calculation():

    result = calculate_eta(
        prep_minutes=15,
        restaurant_lat=13.04221,
        restaurant_lng=77.61355,
        customer_lat=13.03500,
        customer_lng=77.60000
    )

    print("\nETA result:", result)

    assert result["prep_minutes"] == 15
    assert result["travel_minutes"] >= 0
    assert result["total_eta_minutes"] >= 15


if __name__ == "__main__":
    test_distance_calculation()
    test_eta_calculation()
