import traceback
from fastapi import APIRouter, Depends, HTTPException, status
from app.schemas.cart import CartResponse, CartItemBase
from app.api.deps import get_current_user
from app.db.session import get_session
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy.orm import selectinload
from app.models import Cart, CartItem
from datetime import datetime, timezone

router = APIRouter()

@router.get("/", response_model=CartResponse)
async def get_cart(current_user: dict = Depends(get_current_user), db: AsyncSession = Depends(get_session)):
    uid = current_user["uid"]
    
    # Load items and their related product details
    result = await db.execute(
        select(Cart)
        .options(selectinload(Cart.items).selectinload(CartItem.product))
        .where(Cart.uid == uid)
    )
    cart = result.scalars().first()
    
    if not cart:
        return {"items": [], "subtotal": 0.0, "uid": uid, "updated_at": datetime.now(timezone.utc).isoformat()}
    
    items = []
    for i in cart.items:
        items.append({
            "product_id": i.product_id,
            "product_title": i.product.title if i.product else "Unknown Product",
            "product_image": i.product.image_url if i.product else None,
            "quantity": i.quantity,
            "price": i.price,
        })
        
    return {
        "uid": cart.uid,
        "subtotal": cart.subtotal,
        "items": items,
        "updated_at": cart.updated_at.isoformat() if cart.updated_at else datetime.now(timezone.utc).isoformat()
    }

@router.post("/add", response_model=CartResponse)
async def add_to_cart(item: CartItemBase, current_user: dict = Depends(get_current_user), db: AsyncSession = Depends(get_session)):
    uid = current_user["uid"]
    
    result = await db.execute(
        select(Cart)
        .options(selectinload(Cart.items).selectinload(CartItem.product))
        .where(Cart.uid == uid)
    )
    cart = result.scalars().first()
    
    if not cart:
        cart = Cart(uid=uid, subtotal=0.0)
        db.add(cart)
        await db.flush()
        result = await db.execute(select(Cart).options(selectinload(Cart.items)).where(Cart.uid == uid))
        cart = result.scalars().first()
        
    found_item = None
    for i in cart.items:
        if i.product_id == item.product_id:
            found_item = i
            break
    
    if found_item:
        found_item.quantity += item.quantity
    else:
        new_item = CartItem(
            cart_uid=uid,
            product_id=item.product_id,
            quantity=item.quantity,
            price=item.price
        )
        db.add(new_item)
        
    await db.commit()
    
    # Force expiration of items list so re-fetch actually hits the DB
    db.expire(cart, ["items"])
    
    # Re-fetch everything for response and subtotal calculation
    result = await db.execute(
        select(Cart)
        .options(selectinload(Cart.items).selectinload(CartItem.product))
        .where(Cart.uid == uid)
    )
    cart = result.scalars().first()
    
    # Calculate subtotal from fetched items and update
    cart.subtotal = sum(i.price * i.quantity for i in cart.items)
    await db.commit()
    
    items = []
    for i in cart.items:
        items.append({
            "product_id": i.product_id,
            "product_title": i.product.title if i.product else "Unknown Product",
            "product_image": i.product.image_url if i.product else None,
            "quantity": i.quantity,
            "price": i.price,
        })
        
    return {
        "uid": cart.uid,
        "subtotal": cart.subtotal,
        "items": items,
        "updated_at": cart.updated_at.isoformat()
    }

@router.put("/update", response_model=CartResponse)
async def update_cart_item(item: CartItemBase, current_user: dict = Depends(get_current_user), db: AsyncSession = Depends(get_session)):
    try:
        uid = current_user["uid"]
        
        result = await db.execute(
            select(Cart)
            .options(selectinload(Cart.items).selectinload(CartItem.product))
            .where(Cart.uid == uid)
        )
        cart = result.scalars().first()
        
        if not cart:
            raise HTTPException(status_code=404, detail="Cart not found")
            
        found_item = None
        for i in cart.items:
            if i.product_id == item.product_id:
                found_item = i
                break
        
        if not found_item:
            raise HTTPException(status_code=404, detail="Item not in cart")
            
        if item.quantity <= 0:
            await db.delete(found_item)
        else:
            found_item.quantity = item.quantity
            
        await db.commit()
        
        # Force refresh of items
        db.expire(cart, ["items"])

        # Re-fetch everything for response and subtotal calculation
        result = await db.execute(
            select(Cart)
            .options(selectinload(Cart.items).selectinload(CartItem.product))
            .where(Cart.uid == uid)
        )
        cart = result.scalars().first()
        
        # Calculate subtotal if it was deleted or changed
        cart.subtotal = sum(i.price * i.quantity for i in cart.items)
        await db.commit()
        
        items = []
        for i in cart.items:
            items.append({
                "product_id": i.product_id,
                "product_title": i.product.title if i.product else "Unknown Product",
                "product_image": i.product.image_url if i.product else None,
                "quantity": i.quantity,
                "price": i.price,
            })
            
        return {
            "uid": cart.uid,
            "subtotal": cart.subtotal,
            "items": items,
            "updated_at": cart.updated_at.isoformat() if cart.updated_at else datetime.now(timezone.utc).isoformat()
        }
    except Exception as e:
        print(traceback.format_exc())
        raise HTTPException(status_code=500, detail="Internal Server Error during cart update")

@router.delete("/remove/{product_id}", response_model=CartResponse)
async def remove_from_cart(product_id: str, current_user: dict = Depends(get_current_user), db: AsyncSession = Depends(get_session)):
    uid = current_user["uid"]
    
    result = await db.execute(
        select(Cart)
        .options(selectinload(Cart.items).selectinload(CartItem.product))
        .where(Cart.uid == uid)
    )
    cart = result.scalars().first()
    
    if not cart:
        raise HTTPException(status_code=404, detail="Cart not found")
        
    item_to_remove = next((i for i in cart.items if i.product_id == product_id), None)
    if not item_to_remove:
        raise HTTPException(status_code=404, detail="Item not in cart")
        
    await db.delete(item_to_remove)
    await db.commit()
    
    # Force refresh of items
    db.expire(cart, ["items"])

    # Re-fetch everything for response
    result = await db.execute(
        select(Cart)
        .options(selectinload(Cart.items).selectinload(CartItem.product))
        .where(Cart.uid == uid)
    )
    cart = result.scalars().first()
    
    # Update and save subtotal
    cart.subtotal = sum(i.price * i.quantity for i in cart.items)
    await db.commit()
    
    items = []
    for i in cart.items:
        items.append({
            "product_id": i.product_id,
            "product_title": i.product.title if i.product else "Unknown Product",
            "product_image": i.product.image_url if i.product else None,
            "quantity": i.quantity,
            "price": i.price,
        })
        
    return {
        "uid": cart.uid,
        "subtotal": cart.subtotal,
        "items": items,
        "updated_at": cart.updated_at.isoformat() if cart.updated_at else datetime.now(timezone.utc).isoformat()
    }
