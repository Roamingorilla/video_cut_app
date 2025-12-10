from fastapi import Request, HTTPException, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from firebase_config import verify_firebase_token, get_user_by_uid
from typing import Optional


security = HTTPBearer()


async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)) -> dict:
    """
    Verify Firebase token and return user information
    
    Args:
        credentials: HTTP Authorization credentials
        
    Returns:
        User information dictionary
        
    Raises:
        HTTPException: If token is invalid or missing
    """
    if not credentials:
        print("❌ No credentials provided")
        raise HTTPException(
            status_code=401,
            detail="Missing authentication token"
        )
    
    try:
        # Verify token
        user_info = verify_firebase_token(credentials.credentials)
        print(f"✅ Token verified for user: {user_info['uid']}")
        
        # Get additional user details from Firebase Auth
        user_details = get_user_by_uid(user_info["uid"])
        print(f"✅ User details fetched: {user_details['email']}")
        
        # Ensure user exists in Firestore (auto-create if first time)
        from services.token_service import TokenService
        token_service = TokenService()
        balance_info = token_service.get_user_balance(user_details["uid"])
        print(f"✅ User balance: {balance_info['balance']} tokens, plan: {balance_info['subscription_plan']}")
        
        return user_details
        
    except ValueError as e:
        print(f"❌ Token verification failed: {str(e)}")
        raise HTTPException(
            status_code=401,
            detail=f"Invalid authentication token: {str(e)}"
        )
    except Exception as e:
        print(f"❌ Authentication error: {str(e)}")
        import traceback
        traceback.print_exc()
        raise HTTPException(
            status_code=500,
            detail=f"Authentication error: {str(e)}"
        )


async def get_optional_user(request: Request) -> Optional[dict]:
    """
    Get user information if token is provided, otherwise return None
    Useful for endpoints that work for both authenticated and anonymous users
    """
    auth_header = request.headers.get("Authorization")
    
    if not auth_header or not auth_header.startswith("Bearer "):
        return None
    
    token = auth_header.replace("Bearer ", "")
    
    try:
        user_info = verify_firebase_token(token)
        user_details = get_user_by_uid(user_info["uid"])
        
        # Ensure user exists in Firestore (auto-create if first time)
        from services.token_service import TokenService
        token_service = TokenService()
        token_service.get_user_balance(user_details["uid"])
        
        return user_details
    except:
        return None
