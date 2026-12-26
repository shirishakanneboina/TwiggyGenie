import os
import httpx
from mcp.server.fastmcp import FastMCP, Context

API_URL = os.getenv("TWIGGY_API_URL") or f"http://127.0.0.1:{os.getenv('PORT', '8000')}"

mcp = FastMCP("Twiggy Genie", host="0.0.0.0", stateless_http=True)


async def api(ctx, method, path, **kwargs):
    auth = ctx.request_context.request.headers.get("authorization", "")
    if not auth.startswith("Bearer "):
        raise ValueError("Valid Bearer token required")
    async with httpx.AsyncClient(timeout=30) as client:
        response = await client.request(method, API_URL + path, headers={"Authorization": auth}, **kwargs)
    if response.status_code >= 400:
        raise ValueError(response.text)
    return response.json()


@mcp.tool()
async def search_restaurants(ctx: Context, max_price: float | None = None, max_eta: int | None = None,
                             cuisine: str | None = None, min_spice_level: int | None = None,
                             diet: str = "", exclude_allergens: str = "", query: str = ""):
    """Safe dishes in the user's city. min_spice_level is 1-5, diet is jain/veg/eggetarian/nonveg,
    exclude_allergens is comma-separated, query matches the dish name, max_eta is in minutes."""
    params = dict(max_price=max_price, max_eta=max_eta, cuisine=cuisine, min_spice_level=min_spice_level,
                  diet=diet, exclude_allergens=exclude_allergens, query=query)
    return await api(ctx, "GET", "/restaurants/search", params={k: v for k, v in params.items() if v is not None})


@mcp.tool()
async def get_menu(restaurant_id: str, ctx: Context):
    """Menu of one restaurant, filtered for the user's diet and allergens."""
    return await api(ctx, "GET", f"/restaurants/{restaurant_id}/menu")


@mcp.tool()
async def get_cart(ctx: Context):
    """View the cart."""
    return await api(ctx, "GET", "/cart/")


@mcp.tool()
async def add_to_cart(dish_id: str, ctx: Context, quantity: int = 1):
    """Add a dish to the cart."""
    return await api(ctx, "POST", "/cart/add", json={"dish_id": dish_id, "quantity": quantity})


@mcp.tool()
async def update_cart_item(cart_item_id: int, quantity: int, ctx: Context):
    """Change the quantity of a cart item."""
    return await api(ctx, "PUT", f"/cart/update/{cart_item_id}", json={"quantity": quantity})


@mcp.tool()
async def remove_from_cart(cart_item_id: int, ctx: Context):
    """Remove a cart item."""
    return await api(ctx, "DELETE", f"/cart/remove/{cart_item_id}")


@mcp.tool()
async def preview_order(ctx: Context):
    """Preview the order. Show it to the user before confirming."""
    return await api(ctx, "POST", "/orders/preview", json={})


@mcp.tool()
async def confirm_order(confirmation_id: int, ctx: Context, confirm_large_order: bool = False):
    """Place the order only after the user approves. Above 2000 rupees ask a second time."""
    return await api(ctx, "POST", "/orders/confirm",
                     json={"confirmation_id": confirmation_id, "confirm_large_order": confirm_large_order})


@mcp.tool()
async def get_order_status(order_id: int, ctx: Context):
    """Track an order."""
    return await api(ctx, "GET", f"/orders/{order_id}")
