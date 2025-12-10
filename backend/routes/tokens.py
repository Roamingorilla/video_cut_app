from fastapi import APIRouter, Depends, HTTPException
from auth_middleware import get_current_user
from models import TokenBalance, TokenTransaction
from services.token_service import TokenService

router = APIRouter()
token_service = TokenService()


@router.get("/balance", response_model=TokenBalance)
async def get_token_balance(user: dict = Depends(get_current_user)):
    """
    Get current user's token balance and subscription info
    """
    try:
        balance = token_service.get_user_balance(user['uid'])
        return TokenBalance(**balance)
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to get token balance: {str(e)}"
        )


@router.get("/history")
async def get_token_history(
    user: dict = Depends(get_current_user),
    limit: int = 50
):
    """
    Get token transaction history for current user
    """
    try:
        transactions = token_service.get_transaction_history(user['uid'], limit)
        return {'transactions': transactions}
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to get transaction history: {str(e)}"
        )


@router.post("/purchase")
async def purchase_tokens(
    amount: int,
    user: dict = Depends(get_current_user)
):
    """
    Purchase additional tokens (placeholder for Stripe integration)
    """
    # TODO: Integrate with Stripe for actual payment processing
    # For now, this is a placeholder
    
    if amount < 100:
        raise HTTPException(
            status_code=400,
            detail="Minimum purchase is 100 tokens"
        )
    
    # In production, verify payment with Stripe first
    # Then add tokens
    
    success = token_service.add_tokens(
        user['uid'],
        amount,
        f"Token purchase: {amount} tokens"
    )
    
    if success:
        balance = token_service.get_user_balance(user['uid'])
        return {
            'success': True,
            'message': f'Successfully purchased {amount} tokens',
            'new_balance': balance['balance']
        }
    else:
        raise HTTPException(
            status_code=500,
            detail="Failed to add tokens"
        )


@router.post("/subscribe")
async def subscribe_to_plan(
    plan: str,
    user: dict = Depends(get_current_user)
):
    """
    Subscribe to a plan (placeholder for Stripe integration)
    """
    # TODO: Integrate with Stripe for subscription management
    
    plans = {
        'basic': {'tokens': 300, 'price': 9.99},
        'pro': {'tokens': 1000, 'price': 24.99},
        'enterprise': {'tokens': -1, 'price': 49.99}  # -1 = unlimited
    }
    
    if plan not in plans:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid plan. Choose from: {', '.join(plans.keys())}"
        )
    
    plan_info = plans[plan]
    
    # In production, create Stripe subscription first
    # Then update user's plan
    
    success = token_service.update_subscription(
        user['uid'],
        plan,
        plan_info['tokens']
    )
    
    if success:
        balance = token_service.get_user_balance(user['uid'])
        return {
            'success': True,
            'message': f'Successfully subscribed to {plan} plan',
            'plan': plan,
            'monthly_tokens': plan_info['tokens'],
            'current_balance': balance['balance']
        }
    else:
        raise HTTPException(
            status_code=500,
            detail="Failed to update subscription"
        )
