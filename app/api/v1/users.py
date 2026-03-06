from fastapi import APIRouter, Depends
from app.api.deps import get_current_active_user

router = APIRouter()

@router.get("/me")
def get_my_profile(current_user: dict = Depends(get_current_active_user)):
    """ Returns the currently logged in user's dictionary state. """
    return current_user
