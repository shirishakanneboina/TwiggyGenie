from sqlmodel import Session, select

from app.models import User, Restaurant, Dish, Cart, CartItem
from app.services.restaurant_service import is_dish_safe


def get_user_cart(session: Session, user_id: int):
    statement = select(Cart).where(Cart.user_id == user_id)
    return session.exec(statement).first()


def add_item_to_cart(
    session: Session,
    user: User,
    dish_id: str,
    quantity: int = 1
):
    if quantity < 1:
        raise ValueError("Quantity must be at least 1.")

    # Find the selected dish
    dish = session.get(Dish, dish_id)

    if not dish:
        raise ValueError("Dish not found.")

    # Find the restaurant
    restaurant = session.get(Restaurant, dish.restaurant_id)

    if not restaurant:
        raise ValueError("Restaurant not found.")

    if not restaurant.is_open:
        raise ValueError("This restaurant is currently closed.")

    # Check dietary and allergen restrictions
    if not is_dish_safe(dish, user.diet, user.allergens or []):
        raise ValueError(
            "This dish does not match your dietary or allergen restrictions."
        )

    # Get the user's existing cart
    cart = get_user_cart(session, user.id)

    if cart:
        # Do not allow mixing restaurants in one cart
        if cart.restaurant_id != dish.restaurant_id:
            raise ValueError(
                "Your cart already contains items from another restaurant. "
                "Please clear your existing cart before choosing another restaurant."
            )
    else:
        # Create a new cart
        cart = Cart(
            user_id=user.id,
            restaurant_id=dish.restaurant_id
        )

        session.add(cart)
        session.commit()
        session.refresh(cart)

    # Check whether this dish is already in the cart
    statement = select(CartItem).where(
        CartItem.cart_id == cart.id,
        CartItem.dish_id == dish_id
    )

    existing_item = session.exec(statement).first()

    if existing_item:
        existing_item.quantity += quantity
        session.add(existing_item)
    else:
        cart_item = CartItem(
            cart_id=cart.id,
            dish_id=dish.id,
            quantity=quantity,
            unit_price=dish.price
        )
        session.add(cart_item)

    session.commit()

    return view_cart(session, user.id)


def view_cart(session: Session, user_id: int):
    cart = get_user_cart(session, user_id)

    if not cart:
        return {
            "cart_id": None,
            "restaurant_id": None,
            "items": [],
            "total_items": 0,
            "total_price": 0
        }

    statement = select(CartItem).where(
        CartItem.cart_id == cart.id
    )

    cart_items = session.exec(statement).all()

    items = []
    total_price = 0
    total_quantity = 0

    for item in cart_items:
        dish = session.get(Dish, item.dish_id)

        if not dish:
            continue

        subtotal = item.unit_price * item.quantity

        items.append({
            "cart_item_id": item.id,
            "dish_id": dish.id,
            "dish_name": dish.name,
            "quantity": item.quantity,
            "unit_price": item.unit_price,
            "subtotal": round(subtotal, 2)
        })

        total_price += subtotal
        total_quantity += item.quantity

    restaurant = session.get(Restaurant, cart.restaurant_id)

    return {
        "cart_id": cart.id,
        "restaurant_id": cart.restaurant_id,
        "restaurant_name": restaurant.name if restaurant else None,
        "items": items,
        "total_items": total_quantity,
        "total_price": round(total_price, 2)
    }


def remove_item_from_cart(
    session: Session,
    user_id: int,
    cart_item_id: int
):
    cart = get_user_cart(session, user_id)

    if not cart:
        raise ValueError("Your cart is empty.")

    item = session.get(CartItem, cart_item_id)

    if not item or item.cart_id != cart.id:
        raise ValueError("Cart item not found.")

    session.delete(item)
    session.commit()

    # Delete the cart if no items remain
    remaining = session.exec(
        select(CartItem).where(CartItem.cart_id == cart.id)
    ).all()

    if not remaining:
        session.delete(cart)
        session.commit()

    return view_cart(session, user_id)


def update_cart_item_quantity(
    session: Session,
    user_id: int,
    cart_item_id: int,
    quantity: int
):
    if quantity < 1:
        raise ValueError("Quantity must be at least 1.")

    cart = get_user_cart(session, user_id)

    if not cart:
        raise ValueError("Your cart is empty.")

    item = session.get(CartItem, cart_item_id)

    if not item or item.cart_id != cart.id:
        raise ValueError("Cart item not found.")

    item.quantity = quantity

    session.add(item)
    session.commit()

    return view_cart(session, user_id)
 