from pydantic import BaseModel, ConfigDict
from typing import List, Optional
from datetime import datetime

class OrderItemResponse(BaseModel):
    product_id: str
    quantity: int
    price: float
    product_title: Optional[str] = None
    product_image: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)

class OrderCreate(BaseModel):
    shipping_address: str
    payment_method: str = "card"

class OrderResponse(BaseModel):
    order_id: str
    user_id: str
    total_amount: float
    status: str
    payment_intent_id: Optional[str] = None
    shipping_address: str
    created_at: datetime
    items: List[OrderItemResponse]

    model_config = ConfigDict(from_attributes=True)
