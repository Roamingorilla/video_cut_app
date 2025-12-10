from fastapi import APIRouter, Depends, HTTPException
from auth_middleware import get_current_user, get_optional_user
from models import UserInfo

router = APIRouter()


@router.get("/me", response_model=UserInfo)
async def get_current_user_info(user: dict = Depends(get_current_user)):
    """
    Get current authenticated user's information
    """
    from services.token_service import TokenService
    token_service = TokenService()
    
    balance = token_service.get_user_balance(user['uid'])
    
    return UserInfo(
        user_id=user['uid'],
        email=user['email'],
        display_name=user.get('display_name'),
        photo_url=user.get('photo_url'),
        created_at=balance.get('created_at', None),
        subscription_plan=balance['subscription_plan'],
        token_balance=balance['balance']
    )


@router.post("/verify")
async def verify_token(user: dict = Depends(get_current_user)):
    """
    Verify that the provided token is valid
    """
    return {
        'valid': True,
        'user_id': user['uid'],
        'email': user['email']
    }
