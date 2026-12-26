
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlmodel import Session

from app.database import get_session
from app.dependencies import get_current_user
from app.models import User

from app.services.cart_service import (
    add_item_to_cart,
    view_cart,
    remove_item_from_cart,
    update_cart_item_quantity
)


router = APIRouter(
    prefix="/cart",
    tags=["Cart"]
)


class AddCartItemRequest(BaseModel):
    dish_id: str
    quantity: int = Field(default=1, ge=1)


class UpdateCartItemRequest(BaseModel):
    quantity: int = Field(ge=1)


@router.get("/")
def get_cart(
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user)
):
    return view_cart(session, current_user.id)


@router.post("/add")
def add_to_cart(
    request: AddCartItemRequest,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user)
):
    try:
        return add_item_to_cart(
            session,
            current_user,
            request.dish_id,
            request.quantity
        )
    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )


@router.delete("/remove/{cart_item_id}")
def remove_from_cart(
    cart_item_id: int,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user)
):
    try:
        return remove_item_from_cart(
            session,
            current_user.id,
            cart_item_id
        )
    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )


@router.put("/update/{cart_item_id}")
def update_cart_quantity(
    cart_item_id: int,
    request: UpdateCartItemRequest,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user)
):
    try:
        return update_cart_item_quantity(
            session,
            current_user.id,
            cart_item_id,
            request.quantity
        )
    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )
