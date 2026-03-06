from fastapi import APIRouter, Depends, HTTPException, status
from typing import List
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy.orm import selectinload
from app.db.session import get_session
from app.api.deps import get_current_user
from app.models import Cart, Order, OrderItem, CartItem
from app.schemas.order import OrderCreate, OrderResponse
import uuid
from datetime import datetime
import traceback

router = APIRouter()

@router.post("/", response_model=OrderResponse)
async def create_order(order_in: OrderCreate, current_user: dict = Depends(get_current_user), db: AsyncSession = Depends(get_session)):
    try:
        uid = current_user["uid"]
        
        # 1. Fetch user's cart with items and product details
        result = await db.execute(
            select(Cart)
            .options(selectinload(Cart.items).selectinload(CartItem.product))
            .where(Cart.uid == uid)
        )
        cart = result.scalars().first()
        
        if not cart or not cart.items:
            raise HTTPException(status_code=400, detail="Cart is empty")
            
        # 2. Create Order
        order_id = str(uuid.uuid4())
        new_order = Order(
            order_id=order_id,
            user_id=uid,
            total_amount=cart.subtotal,
            shipping_address=order_in.shipping_address,
            status="pending",
            payment_intent_id=f"pi_{uuid.uuid4().hex[:10]}" # Mocked
        )
        db.add(new_order)
        
        # 3. Create OrderItems from CartItems
        for item in cart.items:
            order_item = OrderItem(
                order_id=order_id,
                product_id=item.product_id,
                quantity=item.quantity,
                price=item.price
            )
            db.add(order_item)
            
        # 4. Clear Cart
        for item in cart.items:
            await db.delete(item)
        cart.subtotal = 0.0
        
        await db.commit()
        
        # 5. Re-fetch order with items and product details for response
        result = await db.execute(
            select(Order)
            .options(selectinload(Order.items).selectinload(OrderItem.product))
            .where(Order.order_id == order_id)
        )
        order = result.scalars().first()
        
        # Construct response manually to ensure product details are included
        items_data = []
        for i in order.items:
            items_data.append({
                "product_id": i.product_id,
                "quantity": i.quantity,
                "price": i.price,
                "product_title": i.product.title if i.product else "Unknown",
                "product_image": i.product.image_url if i.product else None
            })
            
        return {
            "order_id": order.order_id,
            "user_id": order.user_id,
            "total_amount": order.total_amount,
            "status": order.status,
            "payment_intent_id": order.payment_intent_id,
            "shipping_address": order.shipping_address,
            "created_at": order.created_at,
            "items": items_data
        }
    except Exception as e:
        print(traceback.format_exc())
        raise HTTPException(status_code=500, detail=f"Internal Server Error: {str(e)}")

@router.get("/", response_model=List[OrderResponse])
async def get_my_orders(current_user: dict = Depends(get_current_user), db: AsyncSession = Depends(get_session)):
    try:
        uid = current_user["uid"]
        result = await db.execute(
            select(Order)
            .options(selectinload(Order.items).selectinload(OrderItem.product))
            .where(Order.user_id == uid)
            .order_by(Order.created_at.desc())
        )
        orders = result.scalars().all()
        
        response = []
        for o in orders:
            items_data = []
            for i in o.items:
                items_data.append({
                    "product_id": i.product_id,
                    "quantity": i.quantity,
                    "price": i.price,
                    "product_title": i.product.title if i.product else "Unknown",
                    "product_image": i.product.image_url if i.product else None
                })
            response.append({
                "order_id": o.order_id,
                "user_id": o.user_id,
                "total_amount": o.total_amount,
                "status": o.status,
                "payment_intent_id": o.payment_intent_id,
                "shipping_address": o.shipping_address,
                "created_at": o.created_at,
                "items": items_data
            })
        return response
    except Exception:
        print(traceback.format_exc())
        raise HTTPException(status_code=500, detail="Internal Server Error")

@router.get("/{order_id}", response_model=OrderResponse)
async def get_order_details(order_id: str, current_user: dict = Depends(get_current_user), db: AsyncSession = Depends(get_session)):
    try:
        result = await db.execute(
            select(Order)
            .options(selectinload(Order.items).selectinload(OrderItem.product))
            .where(Order.order_id == order_id)
        )
        order = result.scalars().first()
        
        if not order:
            raise HTTPException(status_code=404, detail="Order not found")
            
        if order.user_id != current_user["uid"] and current_user.get("role") != "admin":
            raise HTTPException(status_code=403, detail="Not authorized")
            
        items_data = []
        for i in order.items:
            items_data.append({
                "product_id": i.product_id,
                "quantity": i.quantity,
                "price": i.price,
                "product_title": i.product.title if i.product else "Unknown",
                "product_image": i.product.image_url if i.product else None
            })
            
        return {
            "order_id": order.order_id,
            "user_id": order.user_id,
            "total_amount": order.total_amount,
            "status": order.status,
            "payment_intent_id": order.payment_intent_id,
            "shipping_address": order.shipping_address,
            "created_at": order.created_at,
            "items": items_data
        }
    except Exception:
        print(traceback.format_exc())
        raise HTTPException(status_code=500, detail="Internal Server Error")
