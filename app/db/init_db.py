import asyncio
from app.db.session import engine, Base
from app.models import User, Product, Cart, CartItem, WishlistItem

async def init_db():
    print("Creating all tables in Supabase PostgreSQL...")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    print("Tables created successfully!")

if __name__ == "__main__":
    asyncio.run(init_db())
