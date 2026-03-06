from pydantic import BaseModel, Field, ConfigDict
from typing import Optional, List, Dict
from datetime import datetime

class VariantSchema(BaseModel):
    color: Optional[str] = None
    size: Optional[str] = None
    stock: int = 0
    price_modifier: float = 0.0

class ProductBase(BaseModel):
    title: str
    description: str
    price: float = Field(..., gt=0)
    category: Optional[str] = None
    image_url: Optional[str] = None

class ProductCreate(ProductBase):
    pass

class ProductUpdate(ProductBase):
    title: Optional[str] = None
    description: Optional[str] = None
    price: Optional[float] = None
    category: Optional[str] = None

class ProductInDBBase(ProductBase):
    product_id: str
    seller_id: str
    rating: float = 0.0
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)

class ReviewCreate(BaseModel):
    rating: int = Field(..., ge=1, le=5)
    comment: Optional[str] = None

class ReviewResponse(BaseModel):
    review_id: str
    user_id: str
    full_name: Optional[str] = None
    rating: int
    comment: Optional[str] = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)

class ProductResponse(ProductInDBBase):
    reviews: List[ReviewResponse] = []
