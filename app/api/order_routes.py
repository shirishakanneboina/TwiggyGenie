from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlmodel import Session, select

from app.database import get_session
from app.dependencies import get_current_user
from app.models import (
    User, Cart, CartItem, Dish, Restaurant,
    Order, OrderItem, OrderConfirmation
)

router = APIRouter(prefix="/orders", tags=["Orders"])


class PreviewRequest(BaseModel):
    customer_lat: float = 0
    customer_lng: float = 0


class ConfirmationRequest(BaseModel):
    confirmation_id: int
    confirm_large_order: bool = False


@router.post("/preview")
def preview_order(
    request: PreviewRequest,
    session: Session = Depends(get_session),
    user: User = Depends(get_current_user)
):
    cart = session.exec(
        select(Cart).where(Cart.user_id == user.id)
    ).first()

    if not cart:
        raise HTTPException(400, "Your cart is empty.")

    items = session.exec(
        select(CartItem).where(CartItem.cart_id == cart.id)
    ).all()

    if not items:
        raise HTTPException(400, "Your cart is empty.")

    restaurant = session.get(Restaurant, cart.restaurant_id)

    if not restaurant or not restaurant.is_open:
        raise HTTPException(400, "Restaurant is closed.")

    total = sum(item.quantity * item.unit_price for item in items)

    confirmation = OrderConfirmation(
        user_id=user.id,
        cart_id=cart.id,
        total_price=total
    )

    session.add(confirmation)
    session.commit()
    session.refresh(confirmation)

    return {
        "message": "Order preview generated. Confirm before placing.",
        "confirmation_id": confirmation.id,
        "restaurant": restaurant.name,
        "items": [
            {
                "dish": session.get(Dish, item.dish_id).name,
                "quantity": item.quantity,
                "subtotal": item.quantity * item.unit_price
            }
            for item in items
        ],
        "total_price": total,
        "delivery_address": user.address,
        "customer_lat": request.customer_lat,
        "customer_lng": request.customer_lng,
        "status": "AWAITING_CONFIRMATION",
        "over_budget": total > user.default_budget,
        "needs_large_order_confirmation": total > 2000
    }


@router.post("/confirm")
def confirm_order(
    request: ConfirmationRequest,
    session: Session = Depends(get_session),
    user: User = Depends(get_current_user)
):
    confirmation = session.get(
        OrderConfirmation, request.confirmation_id
    )

    if not confirmation or confirmation.user_id != user.id:
        raise HTTPException(404, "Confirmation not found.")

    if confirmation.status != "PENDING":
        raise HTTPException(400, "This confirmation was already used.")

    cart = session.get(Cart, confirmation.cart_id)

    if not cart or cart.user_id != user.id:
        raise HTTPException(400, "Cart not found.")

    items = session.exec(
        select(CartItem).where(CartItem.cart_id == cart.id)
    ).all()

    if not items:
        raise HTTPException(400, "Your cart is empty.")

    total = sum(item.quantity * item.unit_price for item in items)

    if total != confirmation.total_price:
        raise HTTPException(400, "Cart changed. Generate a new preview.")

    if total > 2000 and not request.confirm_large_order:
        raise HTTPException(400, "Above ₹2000: ask the user again, then set confirm_large_order.")

    restaurant = session.get(Restaurant, cart.restaurant_id)

    if not restaurant or not restaurant.is_open:
        raise HTTPException(400, "Restaurant is closed.")

    order = Order(
        user_id=user.id,
        restaurant_id=cart.restaurant_id,
        total_price=total,
        delivery_address=user.address,
        customer_lat=user.latitude or 0,
        customer_lng=user.longitude or 0,
        status="PLACED"
    )

    session.add(order)
    session.commit()
    session.refresh(order)

    for item in items:
        dish = session.get(Dish, item.dish_id)

        order_item = OrderItem(
            order_id=order.id,
            dish_id=item.dish_id,
            dish_name=dish.name,
            quantity=item.quantity,
            unit_price=item.unit_price,
            subtotal=item.quantity * item.unit_price
        )
        session.add(order_item)

    confirmation.status = "USED"

    for item in items:
        session.delete(item)

    session.flush()
    session.delete(cart)
    session.add(confirmation)
    session.commit()

    return {
        "message": "Order placed successfully!",
        "order_id": order.id,
        "total_price": order.total_price,
        "status": order.status
    }


@router.get("/{order_id}")
def get_order(
    order_id: int,
    session: Session = Depends(get_session),
    user: User = Depends(get_current_user)
):
    order = session.get(Order, order_id)

    if not order or order.user_id != user.id:
        raise HTTPException(404, "Order not found.")

    items = session.exec(
        select(OrderItem).where(OrderItem.order_id == order.id)
    ).all()

    # Status simulator: one step per minute
    age = datetime.now(timezone.utc).replace(tzinfo=None) - order.created_at.replace(tzinfo=None)
    steps = ["PLACED", "PREPARING", "OUT_FOR_DELIVERY", "DELIVERED"]

    return {
        "order_id": order.id,
        "restaurant_id": order.restaurant_id,
        "items": [
            {
                "dish": item.dish_name,
                "quantity": item.quantity,
                "subtotal": item.subtotal
            }
            for item in items
        ],
        "total_price": order.total_price,
        "status": steps[min(int(age.total_seconds() // 60), 3)]
    }