import os
import shutil
from datetime import datetime
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from sqlalchemy.orm import Session

from app.auth import create_access_token, hash_password, verify_password
from app.database import get_db
from app.models import User
from app.schemas import UserLogin


router = APIRouter(prefix="/api/auth", tags=["Authentication"])
UPLOAD_DIR = Path(__file__).resolve().parents[2] / "uploads"
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)


def save_upload(file: Optional[UploadFile]) -> str:
    if not file or not file.filename:
        return ""

    if not (file.content_type or "").startswith("image/"):
        raise HTTPException(status_code=400, detail="Only image files are allowed")

    # Save files with a timestamp prefix so uploads do not overwrite each other.
    filename = f"{int(datetime.utcnow().timestamp() * 1000)}-{file.filename.replace(' ', '_')}"
    destination = UPLOAD_DIR / filename

    with destination.open("wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    return f"/uploads/{filename}"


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


@router.post("/register", status_code=status.HTTP_201_CREATED)
async def register_user(
    name: str = Form(...),
    address: str = Form(...),
    email: str = Form(...),
    password: str = Form(...),
    contactNumber: str = Form(...),
    dob: str = Form(...),
    role: str = Form(default="user"),
    profilePhoto: Optional[UploadFile] = File(default=None),
    db: Session = Depends(get_db),
):
    normalized_email = email.strip().lower()
    normalized_role = "admin" if role == "admin" else "user"

    existing_user = db.query(User).filter(User.email == normalized_email).first()
    if existing_user:
        raise HTTPException(status_code=400, detail="User already exists")

    try:
        parsed_dob = datetime.strptime(dob, "%Y-%m-%d").date()
    except ValueError as error:
        raise HTTPException(status_code=400, detail="DOB must be in YYYY-MM-DD format") from error

    image_path = save_upload(profilePhoto)

    user = User(
        name=name.strip(),
        address=address.strip(),
        email=normalized_email,
        password=hash_password(password),
        contact_number=contactNumber.strip(),
        dob=parsed_dob,
        profile_photo=image_path,
        role=normalized_role,
        status="active",
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    return {
        "message": "User registered successfully",
        "user": serialize_user(user),
    }


@router.post("/login")
def login_user(payload: UserLogin, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == payload.email.lower()).first()

    if not user or not verify_password(payload.password, user.password):
        raise HTTPException(status_code=401, detail="Invalid email or password")

    if user.status != "active":
        raise HTTPException(status_code=403, detail="Your account is inactive")

    token = create_access_token({"id": user.id, "role": user.role})

    return {
        "message": "Login successful",
        "token": token,
        "user": serialize_user(user),
    }
