from fastapi import APIRouter , Depends
from core.security import verify_token
router = APIRouter(tags=["Home"])

@router.get("/")
def home(user = Depends(verify_token)):
    return {
        "message": "Welcome to FinTrack API!",
        "status": "Running Structure" , 
        "current" : user 
    }
