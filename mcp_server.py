
import os
import httpx

from mcp.server.fastmcp import FastMCP, Context

API_URL = os.getenv(
    "TWIGGY_API_URL",
    "http://127.0.0.1:8000"
)

mcp = FastMCP(
    "Twiggy Genie",
    host="127.0.0.1",
    port=8001
)


def get_headers(ctx: Context):
    request = ctx.request_context.request
    authorization = request.headers.get("authorization")

    if not authorization or not authorization.startswith("Bearer "):
        raise ValueError("Valid Bearer token required")

    return {"Authorization": authorization}


async def api_request(ctx, method, path, **kwargs):
    headers = get_headers(ctx)

    async with httpx.AsyncClient(timeout=30) as client:
        response = await client.request(
            method,
            f"{API_URL}{path}",
            headers=headers,
            **kwargs
        )

    if response.status_code >= 400:
        raise ValueError(response.text)

    return response.json()


@mcp.tool()
async def search_restaurants(
    city: str,
    customer_lat: float,
    customer_lng: float,
    diet: str = "veg",
    max_price: float = 500,
    ctx: Context = None
):
    """Search restaurants based on city, diet and budget."""

    return await api_request(
        ctx,
        "GET",
        "/restaurants/search",
        params={
            "city": city,
            "customer_lat": customer_lat,
            "customer_lng": customer_lng,
            "diet": diet,
            "max_price": max_price
        }
    )


@mcp.tool()
async def get_cart(ctx: Context):
    """View the user's cart."""

    return await api_request(
        ctx, "GET", "/cart/"
    )


@mcp.tool()
async def add_to_cart(
    dish_id: str,
    quantity: int = 1,
    ctx: Context = None
):
    """Add a dish to the cart."""

    return await api_request(
        ctx,
        "POST",
        "/cart/add",
        json={
            "dish_id": dish_id,
            "quantity": quantity
        }
    )


@mcp.tool()
async def preview_order(
    customer_lat: float,
    customer_lng: float,
    ctx: Context = None
):
    """Preview an order before confirmation."""

    return await api_request(
        ctx,
        "POST",
        "/orders/preview",
        json={
            "customer_lat": customer_lat,
            "customer_lng": customer_lng
        }
    )


@mcp.tool()
async def confirm_order(
    confirmation_id: int,
    ctx: Context = None
):
    """Confirm an order after user approval."""

    return await api_request(
        ctx,
        "POST",
        "/orders/confirm",
        json={
            "confirmation_id": confirmation_id
        }
    )


if __name__ == "__main__":
    mcp.run(transport="streamable-http")
