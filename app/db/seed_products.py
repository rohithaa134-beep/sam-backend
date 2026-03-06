import asyncio
import uuid
from datetime import datetime
from app.db.session import SessionLocal, engine, Base
from app.models import User, Product, Review, Order, OrderItem
from app.core.security import get_password_hash

async def seed_products():
    print("Ensuring database tables exist...")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
        
    print("Seeding boutique data into local database...")
    async with SessionLocal() as db:
        # 1. Create a dummy seller if not exists
        seller_email = "seller@example.com"
        from sqlalchemy import select
        result = await db.execute(select(User).where(User.email == seller_email))
        seller = result.scalars().first()
        
        if not seller:
            print("Creating default seller user...")
            seller = User(
                uid=str(uuid.uuid4()),
                email=seller_email,
                full_name="Samanvi Collections Admin",
                role="admin",
                hashed_password=get_password_hash("seller123"),
                created_at=datetime.utcnow(),
                updated_at=datetime.utcnow()
            )
            db.add(seller)
            await db.commit()
            await db.refresh(seller)
        
        seller_id = seller.uid

        # 2. Define 12 sample products (Jewellery)
        products_data = [
            {"title": "Royal Gold Choker Set", "price": 1499.99, "category": "Necklaces", "description": "Exquisite 22k gold plated bridal choker set with semi-precious stones.", "image_url": "https://images.unsplash.com/photo-1515562141207-7a88fb7ce338?w=800&q=80"},
            {"title": "Diamond Solitaire Ring", "price": 2499.00, "category": "Rings", "description": "Classic 1-carat diamond solitaire ring in 18k white gold band.", "image_url": "https://images.unsplash.com/photo-1601121141461-9d66173a2656?w=800&q=80"},
            {"title": "Rose Gold Luxury Watch", "price": 850.00, "category": "Watches", "description": "Elegant rose gold designer watch with crystal-encrusted dial.", "image_url": "https://images.unsplash.com/photo-1617038220319-276d3cfab638?w=800&q=80"},
            {"title": "Emerald Drop Earrings", "price": 599.00, "category": "Earrings", "description": "Stunning natural emerald drop earrings surrounded by tiny zircon stones.", "image_url": "https://images.unsplash.com/photo-1535632066927-ab7c9ab60908?w=800&q=80"},
            {"title": "Pearl Infinity Bracelet", "price": 285.00, "category": "Bracelets", "description": "Handpicked fresh-water pearls with a delicate 14k gold infinity link.", "image_url": "https://images.unsplash.com/photo-1573408301185-9146fe634ad0?w=800&q=80"},
            {"title": "Antique Temple Necklace", "price": 3200.00, "category": "Necklaces", "description": "Handcrafted temple jewellery featuring intricate carvings of deities.", "image_url": "https://images.unsplash.com/photo-1599643477877-530eb83ba8eb?w=800&q=80"},
            {"title": "Sapphire Tennis Bracelet", "price": 1250.00, "category": "Bracelets", "description": "A continuous line of brilliant blue sapphires set in sterling silver.", "image_url": "https://images.unsplash.com/photo-1611085516476-745a1fdb87a8?w=800&q=80"},
            {"title": "Platinum Wedding Band", "price": 950.00, "category": "Rings", "description": "Clean, minimalist platinum band with a brushed matte finish.", "image_url": "https://images.unsplash.com/photo-1635767798638-3e2827e84a71?w=800&q=80"},
            {"title": "Ruby Cluster Studs", "price": 450.00, "category": "Earrings", "description": "Vibrant pigeons-blood rubies in a classic floral cluster setting.", "image_url": "https://images.unsplash.com/photo-1602173574767-37ac01994b2a?w=800&q=80"},
            {"title": "Vintage Diamond Brooch", "price": 1850.00, "category": "Accessories", "description": "Art-deco inspired brooch encrusted with hand-cut pavé diamonds.", "image_url": "https://images.unsplash.com/photo-1599643478518-a784e5dc4c8f?w=800&q=80"},
            {"title": "Silver Cuff Bracelet", "price": 120.00, "category": "Bracelets", "description": "Bohemian style sterling silver cuff with oxidised detailing.", "image_url": "https://images.unsplash.com/photo-1616154564539-78197779930f?w=800&q=80"},
            {"title": "Limited Edition Chrono", "price": 4500.00, "category": "Watches", "description": "Rare collector's timepiece with mechanical movement and gold casing.", "image_url": "https://images.unsplash.com/photo-1550131313-249ab977c63e?w=800&q=80"}
        ]

        # 3. Add products and mock reviews
        for p_data in products_data:
            check_result = await db.execute(select(Product).where(Product.title == p_data["title"]))
            product = check_result.scalars().first()
            
            if not product:
                product = Product(
                    product_id=str(uuid.uuid4())[:8].upper(),
                    seller_id=seller_id,
                    title=p_data["title"],
                    description=p_data["description"],
                    price=p_data["price"],
                    category=p_data["category"],
                    image_url=p_data["image_url"]
                )
                db.add(product)
                await db.flush()
            else:
                product.image_url = p_data["image_url"]
            
            # Add a sample review if not exists
            rev_result = await db.execute(select(Review).where(Review.product_id == product.product_id))
            if not rev_result.scalars().first():
                review = Review(
                    review_id=str(uuid.uuid4())[:8].upper(),
                    product_id=product.product_id,
                    user_id=seller_id, # Reusing admin as reviewer for demo
                    rating=5,
                    comment="Absolutely breathtaking quality. The craftsmanship is world-class!"
                )
                db.add(review)

        # 4. Create mock orders for different journey stages
        print("Creating mock orders for tracking demo...")
        order_milestones = ["pending", "processing", "shipped", "delivered"]
        for status in order_milestones:
            order_id = f"ORDER-{status.upper()}"
            check_order = await db.execute(select(Order).where(Order.order_id == order_id))
            if not check_order.scalars().first():
                order = Order(
                    order_id=order_id,
                    user_id=seller_id,
                    total_amount=1299.00,
                    status=status,
                    shipping_address="123 Luxury Lane, Emerald City",
                    created_at=datetime.utcnow()
                )
                db.add(order)

        await db.commit()
        print("Boutique data seeded successfully!")

if __name__ == "__main__":
    asyncio.run(seed_products())
