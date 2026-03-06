from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime
from app.schemas.product import ProductResponse

class WishlistToggle(BaseModel):
    product_id: str

class WishlistResponse(BaseModel):
    product_id: str
    created_at: datetime
    product: ProductResponse

    class Config:
        from_attributes = True
