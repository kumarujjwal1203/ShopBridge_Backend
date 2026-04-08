import shutil
from datetime import datetime
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from sqlalchemy.orm import Session

from app.auth import get_current_user
from app.database import get_db
from app.models import Product, User


router = APIRouter(prefix="/api/products", tags=["Products"])
UPLOAD_DIR = Path(__file__).resolve().parents[2] / "uploads"
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)


def save_upload(file: Optional[UploadFile]) -> str:
    if not file or not file.filename:
        return ""

    if not (file.content_type or "").startswith("image/"):
        raise HTTPException(status_code=400, detail="Only image files are allowed")

    filename = f"{int(datetime.utcnow().timestamp() * 1000)}-{file.filename.replace(' ', '_')}"
    destination = UPLOAD_DIR / filename

    with destination.open("wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    return f"/uploads/{filename}"


def serialize_product(product: Product) -> dict:
    return {
        "_id": product.id,
        "productName": product.product_name,
        "price": product.price,
        "description": product.description,
        "image": product.image,
        "createdBy": product.created_by,
    }


def remove_upload_file(image_path: str) -> None:
    if not image_path:
        return

    file_path = Path(__file__).resolve().parents[2] / image_path.lstrip("/")
    if file_path.exists() and file_path.is_file():
        file_path.unlink()


@router.post("", status_code=status.HTTP_201_CREATED)
async def create_product(
    productName: str = Form(...),
    price: float = Form(...),
    description: str = Form(...),
    image: Optional[UploadFile] = File(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    image_path = save_upload(image)

    product = Product(
        product_name=productName.strip(),
        price=price,
        description=description.strip(),
        image=image_path,
        created_by=current_user.id,
    )
    db.add(product)
    db.commit()
    db.refresh(product)

    return {
        "message": "Product created successfully",
        "product": serialize_product(product),
    }


@router.get("")
def get_products(db: Session = Depends(get_db)):
    products = db.query(Product).order_by(Product.created_at.desc()).all()
    return [serialize_product(product) for product in products]


@router.delete("/{product_id}")
def delete_product(
    product_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    product = db.query(Product).filter(Product.id == product_id).first()
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")

    if current_user.role != "admin" and product.created_by != current_user.id:
        raise HTTPException(status_code=403, detail="You are not allowed to delete this product")

    image_path = product.image
    db.delete(product)
    db.commit()
    remove_upload_file(image_path)

    return {"message": "Product deleted successfully"}
