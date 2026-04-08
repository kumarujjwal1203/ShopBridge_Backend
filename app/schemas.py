from datetime import date
from typing import Optional

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class UserLogin(BaseModel):
    email: EmailStr
    password: str = Field(min_length=6)


class UserStatusUpdate(BaseModel):
    status: str


class CartCreate(BaseModel):
    productId: int
    quantity: int = Field(default=1, ge=1)


class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True, populate_by_name=True)

    id: int = Field(alias="_id")
    name: str
    address: str
    email: EmailStr
    contactNumber: str
    dob: date
    profilePhoto: str
    role: str
    status: str


class ProductResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True, populate_by_name=True)

    id: int = Field(alias="_id")
    productName: str
    price: float
    description: str
    image: str
    createdBy: int


class CartItemResponse(BaseModel):
    id: int = Field(alias="_id")
    productId: int
    productName: str
    price: float
    description: str
    image: str
    quantity: int


class AuthResponse(BaseModel):
    message: str
    token: str
    user: UserResponse


class MessageResponse(BaseModel):
    message: str
    user: Optional[UserResponse] = None
    product: Optional[ProductResponse] = None
