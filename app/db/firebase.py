import firebase_admin
from firebase_admin import credentials, firestore, auth, storage
from app.core.config import settings
import logging
import os

logger = logging.getLogger(__name__)

def initialize_firebase():
    if not firebase_admin._apps:
        try:
            if os.path.exists(settings.FIREBASE_CREDENTIALS_PATH):
                cred = credentials.Certificate(settings.FIREBASE_CREDENTIALS_PATH)
                firebase_admin.initialize_app(cred, {
                    'storageBucket': 'your-project-id.appspot.com' # Update in .env or config
                })
                logger.info("Firebase initialized successfully.")
            else:
                l = logging.getLogger(__name__)
                l.warning("Firebase credentials not found at %s. Running in dummy mode for scaffolding.", settings.FIREBASE_CREDENTIALS_PATH)
        except Exception as e:
            logger.error(f"Error initializing Firebase: {e}")

initialize_firebase()

# Lazy loading DB so we don't crash if credentials are not present during import
def get_db():
    try:
        return firestore.client()
    except Exception:
        return None

def get_storage_bucket():
    try:
        return storage.bucket()
    except Exception:
        return None
