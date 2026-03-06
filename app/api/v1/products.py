from fastapi import APIRouter, Depends, HTTPException, status, Query
from typing import List, Optional
from app.schemas.product import ProductCreate, ProductUpdate, ProductResponse, ReviewCreate, ReviewResponse
from app.api.deps import get_current_user, get_seller_user
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy import or_, func
from sqlalchemy.orm import selectinload
from app.db.session import get_session
from app.models import Product, Review, User
import uuid

router = APIRouter()

@router.post("/", response_model=ProductResponse, dependencies=[Depends(get_seller_user)])
async def create_product(product_in: ProductCreate, current_user: dict = Depends(get_current_user), db: AsyncSession = Depends(get_session)):
    product_id = str(uuid.uuid4())
    
    new_product = Product(
        product_id=product_id,
        seller_id=current_user["uid"],
        title=product_in.title,
        description=product_in.description,
        price=product_in.price,
        category=product_in.category,
        image_url=product_in.image_url
    )
    
    db.add(new_product)
    await db.commit()
    await db.refresh(new_product)
    
    return new_product

@router.get("/", response_model=List[ProductResponse])
async def get_products(
    category: Optional[str] = None,
    min_price: Optional[float] = None,
    max_price: Optional[float] = None,
    limit: int = Query(20, le=100),
    offset: int = 0,
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_session)
):
    stmt = select(Product)
    
    if category:
        stmt = stmt.where(Product.category == category)
    if min_price is not None:
        stmt = stmt.where(Product.price >= min_price)
    if max_price is not None:
        stmt = stmt.where(Product.price <= max_price)
        
    stmt = stmt.offset(offset).limit(limit).options(selectinload(Product.reviews).selectinload(Review.user))
    
    result = await db.execute(stmt)
    products = result.scalars().all()
    
    # Fill in reviews and calculate average rating
    for p in products:
        if p.reviews:
            p.rating = sum(r.rating for r in p.reviews) / len(p.reviews)
        else:
            p.rating = 0.0
            
    return products

@router.get("/{product_id}", response_model=ProductResponse)
async def get_product(
    product_id: str, 
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_session)
):
    stmt = select(Product).where(Product.product_id == product_id).options(
        selectinload(Product.reviews).selectinload(Review.user)
    )
    result = await db.execute(stmt)
    product = result.scalars().first()
    
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
        
    if product.reviews:
        product.rating = sum(r.rating for r in product.reviews) / len(product.reviews)
    else:
        product.rating = 0.0
        
    return product

@router.post("/{product_id}/reviews", response_model=ReviewResponse)
async def create_review(
    product_id: str,
    review_in: ReviewCreate,
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_session)
):
    result = await db.execute(select(Product).where(Product.product_id == product_id))
    product = result.scalars().first()
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")

    review_id = str(uuid.uuid4())
    new_review = Review(
        review_id=review_id,
        product_id=product_id,
        user_id=current_user["uid"],
        rating=review_in.rating,
        comment=review_in.comment
    )
    
    db.add(new_review)
    await db.commit()
    await db.refresh(new_review)
    
    # Manually attach user info for the response
    user_result = await db.execute(select(User).where(User.uid == current_user["uid"]))
    user = user_result.scalars().first()
    
    resp = ReviewResponse.model_validate(new_review)
    resp.full_name = user.full_name if user else "Verified Customer"
    return resp
