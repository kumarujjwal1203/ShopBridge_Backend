from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.auth import get_current_user
from app.database import get_db
from app.models import CartItem, Product, User
from app.schemas import CartCreate


router = APIRouter(prefix="/api/cart", tags=["Cart"])


def serialize_cart_item(item: CartItem) -> dict:
    return {
        "_id": item.id,
        "productId": item.product.id,
        "productName": item.product.product_name,
        "price": item.product.price,
        "description": item.product.description,
        "image": item.product.image,
        "quantity": item.quantity,
    }


@router.post("", status_code=status.HTTP_201_CREATED)
def add_to_cart(
    payload: CartCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    product = db.query(Product).filter(Product.id == payload.productId).first()
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")

    cart_item = (
        db.query(CartItem)
        .filter(CartItem.user_id == current_user.id, CartItem.product_id == payload.productId)
        .first()
    )

    if cart_item:
        cart_item.quantity += payload.quantity
    else:
        cart_item = CartItem(
            user_id=current_user.id,
            product_id=payload.productId,
            quantity=payload.quantity,
        )
        db.add(cart_item)

    db.commit()
    db.refresh(cart_item)

    return {
        "message": "Item added to cart",
        "item": serialize_cart_item(cart_item),
    }


@router.get("")
def get_cart(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    items = (
        db.query(CartItem)
        .filter(CartItem.user_id == current_user.id)
        .order_by(CartItem.created_at.desc())
        .all()
    )
    return [serialize_cart_item(item) for item in items]
