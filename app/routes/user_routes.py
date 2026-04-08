import shutil
from datetime import datetime
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from sqlalchemy.orm import Session

from app.auth import get_current_user, require_admin
from app.database import get_db
from app.models import User
from app.schemas import UserStatusUpdate


router = APIRouter(prefix="/api/users", tags=["Users"])
UPLOAD_DIR = Path(__file__).resolve().parents[2] / "uploads"
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)


def serialize_user(user: User) -> dict:
    return {
        "_id": user.id,
        "name": user.name,
        "address": user.address,
        "email": user.email,
        "contactNumber": user.contact_number,
        "dob": user.dob.isoformat(),
        "profilePhoto": user.profile_photo,
        "role": user.role,
        "status": user.status,
    }


def save_upload(file: Optional[UploadFile]) -> str:
    if not file or not file.filename:
        raise HTTPException(status_code=400, detail="Profile photo is required")

    if not (file.content_type or "").startswith("image/"):
        raise HTTPException(status_code=400, detail="Only image files are allowed")

    filename = f"{int(datetime.utcnow().timestamp() * 1000)}-{file.filename.replace(' ', '_')}"
    destination = UPLOAD_DIR / filename

    with destination.open("wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    return f"/uploads/{filename}"


@router.get("")
def get_all_users(
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    users = (
        db.query(User)
        .filter(User.role == "user")
        .order_by(User.created_at.desc())
        .all()
    )
    return [serialize_user(user) for user in users]


@router.put("/status/{user_id}")
def update_user_status(
    user_id: int,
    payload: UserStatusUpdate,
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    if payload.status not in {"active", "inactive"}:
        raise HTTPException(status_code=400, detail="Status must be active or inactive")

    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    user.status = payload.status
    db.commit()
    db.refresh(user)

    return {
        "message": "User status updated successfully",
        "user": serialize_user(user),
    }


@router.get("/profile")
def get_profile(current_user: User = Depends(get_current_user)):
    return serialize_user(current_user)


@router.put("/profile-photo")
async def update_profile_photo(
    profilePhoto: Optional[UploadFile] = File(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    image_path = save_upload(profilePhoto)
    current_user.profile_photo = image_path
    db.commit()
    db.refresh(current_user)

    return {
        "message": "Profile photo updated successfully",
        "user": serialize_user(current_user),
    }
