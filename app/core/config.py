from pydantic_settings import BaseSettings
from functools import lru_cache
from typing import List

class Settings(BaseSettings):
    PROJECT_NAME: str = "Ecommerce Platform API"
    VERSION: str = "1.0.0"
    API_V1_STR: str = "/api/v1"
    
    # Database connection (falling back to local SQLite since Supabase is blocked)
    DATABASE_URL: str = "sqlite+aiosqlite:///./ecommerce.db"
    # Remote Supabase (for reference): "postgresql+asyncpg://postgres:amma%40123A%24%24@db.zrwulbloijmfqjseqosd.supabase.co:5432/postgres"
    
    # CORS
    BACKEND_CORS_ORIGINS: List[str] = ["*"]
    
    # Firebase (In production, load credentials from a file or env var)
    FIREBASE_CREDENTIALS_PATH: str = "firebase-adminsdk.json"
    
    # Stripe
    STRIPE_SECRET_KEY: str = "sk_test_123"
    STRIPE_WEBHOOK_SECRET: str = "whsec_123"
    
    # JWT & Auth
    SECRET_KEY: str = "supersecretkey_please_change_in_production"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24 * 7 # 7 days

    # Email Settings (Gmail)
    MAIL_USERNAME: str = "collectionsinput@gmail.com"
    MAIL_PASSWORD: str = "auga fbdb kgzq tvbo"
    MAIL_FROM: str = "collectionsinput@gmail.com"
    MAIL_PORT: int = 587
    MAIL_SERVER: str = "smtp.gmail.com"
    
    class Config:
        env_file = ".env"
        case_sensitive = True

@lru_cache()
def get_settings():
    return Settings()

settings = get_settings()
