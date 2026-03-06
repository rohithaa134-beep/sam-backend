from pydantic import BaseModel, ConfigDict
from typing import List, Optional
from datetime import datetime

class CartItemBase(BaseModel):
    product_id: str
    product_title: Optional[str] = None
    product_image: Optional[str] = None
    variant_id: Optional[str] = None
    quantity: int
    price: float

class CartItemCreate(CartItemBase):
    pass

class CartBase(BaseModel):
    items: List[CartItemBase] = []
    subtotal: float = 0.0

class CartInDBBase(CartBase):
    uid: str
    updated_at: str | datetime
    
    model_config = ConfigDict(from_attributes=True)

class CartResponse(CartInDBBase):
    pass
