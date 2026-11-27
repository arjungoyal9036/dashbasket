from typing import Literal

from pydantic import BaseModel, Field


class CartItemCreate(BaseModel):
    product_id: int = Field(gt=0)
    quantity: int = Field(default=1, ge=1, le=20)


class CartItemUpdate(BaseModel):
    quantity: int = Field(ge=0, le=20)


class OrderCreate(BaseModel):
    cart_id: str = Field(min_length=1, max_length=80)
    address: str = Field(min_length=5, max_length=240)
    payment_method: Literal["upi", "card", "cod"] = "upi"


class ChatMessage(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(min_length=1, max_length=1200)


class ChatRequest(BaseModel):
    messages: list[ChatMessage] = Field(min_length=1, max_length=10)
