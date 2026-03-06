from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy.orm import selectinload
from app.db.session import get_session
from app.api.deps import get_current_user
from app.models import WishlistItem, Product
from app.schemas.wishlist import WishlistResponse, WishlistToggle
from typing import List

router = APIRouter()

@router.get("/", response_model=List[WishlistResponse])
async def get_wishlist(current_user: dict = Depends(get_current_user), db: AsyncSession = Depends(get_session)):
    uid = current_user["uid"]
    result = await db.execute(
        select(WishlistItem)
        .options(selectinload(WishlistItem.product).selectinload(Product.reviews))
        .where(WishlistItem.user_id == uid)
    )
    items = result.scalars().all()
    
    # Calculate product ratings for the response
    for i in items:
        if i.product.reviews:
            i.product.rating = sum(r.rating for r in i.product.reviews) / len(i.product.reviews)
        else:
            i.product.rating = 0.0
            
    return items

@router.post("/toggle")
async def toggle_wishlist(
    toggle: WishlistToggle, 
    current_user: dict = Depends(get_current_user), 
    db: AsyncSession = Depends(get_session)
):
    uid = current_user["uid"]
    
    # Check if product exists
    prod_result = await db.execute(select(Product).where(Product.product_id == toggle.product_id))
    product = prod_result.scalars().first()
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")

    # Check if already in wishlist
    result = await db.execute(
        select(WishlistItem)
        .where(WishlistItem.user_id == uid, WishlistItem.product_id == toggle.product_id)
    )
    existing_item = result.scalars().first()

    if existing_item:
        await db.delete(existing_item)
        message = "Removed from wishlist"
        is_favorite = False
    else:
        new_item = WishlistItem(user_id=uid, product_id=toggle.product_id)
        db.add(new_item)
        message = "Added to wishlist"
        is_favorite = True

    await db.commit()
    return {"message": message, "is_favorite": is_favorite}
