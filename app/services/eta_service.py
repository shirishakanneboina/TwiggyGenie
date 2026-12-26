
import math


def calculate_distance_km(
    restaurant_lat: float,
    restaurant_lng: float,
    customer_lat: float,
    customer_lng: float
) -> float:

    # Convert degrees into radians
    lat1 = math.radians(restaurant_lat)
    lon1 = math.radians(restaurant_lng)

    lat2 = math.radians(customer_lat)
    lon2 = math.radians(customer_lng)

    # Haversine formula
    delta_lat = lat2 - lat1
    delta_lon = lon2 - lon1

    a = (
        math.sin(delta_lat / 2) ** 2
        + math.cos(lat1)
        * math.cos(lat2)
        * math.sin(delta_lon / 2) ** 2
    )

    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))

    earth_radius_km = 6371

    distance = earth_radius_km * c

    return round(distance, 2)


def calculate_eta(
    prep_minutes: int,
    restaurant_lat: float,
    restaurant_lng: float,
    customer_lat: float,
    customer_lng: float
):

    if prep_minutes < 0:
        raise ValueError("Preparation time cannot be negative")

    distance = calculate_distance_km(
        restaurant_lat,
        restaurant_lng,
        customer_lat,
        customer_lng
    )

    # Approximate road distance from straight-line distance
    road_distance = distance * 1.3

    # Assumed average delivery speed: 20 km/hour
    average_speed_kmph = 20

    travel_minutes = math.ceil(
        (road_distance / average_speed_kmph) * 60
    )

    total_eta = prep_minutes + travel_minutes

    return {
        "distance_km": distance,
        "estimated_road_distance_km": round(road_distance, 2),
        "prep_minutes": prep_minutes,
        "travel_minutes": travel_minutes,
        "total_eta_minutes": total_eta
    }
