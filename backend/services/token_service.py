from firebase_config import get_firestore_client
from datetime import datetime, timedelta
from typing import Dict, Optional
from config import settings
import uuid


class TokenService:
    """Service for managing user tokens and subscriptions"""
    
    def __init__(self):
        self.db = get_firestore_client()
        self.base_cost = settings.BASE_TOKEN_COST
        self.cost_per_minute = settings.TOKEN_COST_PER_MINUTE
    
    def get_user_balance(self, user_id: str) -> Dict:
        """
        Get user's token balance and subscription info
        
        Args:
            user_id: Firebase user ID
            
        Returns:
            Dictionary with balance and subscription details
        """
        user_ref = self.db.collection('users').document(user_id)
        user_doc = user_ref.get()
        
        if not user_doc.exists:
            # Create new user with free tier
            self._initialize_user(user_id)
            user_doc = user_ref.get()
        
        user_data = user_doc.to_dict()
        
        # Check if monthly refresh is needed
        self._check_monthly_refresh(user_id, user_data)
        
        return {
            'user_id': user_id,
            'balance': user_data.get('token_balance', 60),
            'monthly_free_tokens': user_data.get('monthly_free_tokens', 60),
            'subscription_plan': user_data.get('subscription_plan', 'free'),
            'next_refresh': user_data.get('next_refresh'),
            'total_used': user_data.get('total_tokens_used', 0)
        }
    
    def calculate_token_cost(self, video_duration: float) -> int:
        """
        Calculate token cost for processing a video
        
        Args:
            video_duration: Video duration in seconds
            
        Returns:
            Token cost
        """
        duration_minutes = video_duration / 60
        cost = self.base_cost + int(duration_minutes * self.cost_per_minute)
        return max(self.base_cost, cost)
    
    def deduct_tokens(
        self,
        user_id: str,
        amount: int,
        job_id: str,
        description: str = "Video processing"
    ) -> bool:
        """
        Deduct tokens from user's balance
        
        Args:
            user_id: Firebase user ID
            amount: Number of tokens to deduct
            job_id: Processing job ID
            description: Transaction description
            
        Returns:
            True if successful, False if insufficient balance
        """
        user_ref = self.db.collection('users').document(user_id)
        user_doc = user_ref.get()
        
        if not user_doc.exists:
            return False
        
        user_data = user_doc.to_dict()
        current_balance = user_data.get('token_balance', 0)
        
        # Check if user has enough tokens
        if current_balance < amount:
            return False
        
        # Deduct tokens
        new_balance = current_balance - amount
        
        user_ref.update({
            'token_balance': new_balance,
            'total_tokens_used': user_data.get('total_tokens_used', 0) + amount,
            'updated_at': datetime.utcnow()
        })
        
        # Record transaction
        self._record_transaction(
            user_id,
            -amount,
            'debit',
            description,
            job_id
        )
        
        print(f"💰 Deducted {amount} tokens from user {user_id}. New balance: {new_balance}")
        
        return True
    
    def add_tokens(
        self,
        user_id: str,
        amount: int,
        description: str = "Token purchase"
    ) -> bool:
        """
        Add tokens to user's balance
        
        Args:
            user_id: Firebase user ID
            amount: Number of tokens to add
            description: Transaction description
            
        Returns:
            True if successful
        """
        user_ref = self.db.collection('users').document(user_id)
        user_doc = user_ref.get()
        
        if not user_doc.exists:
            self._initialize_user(user_id)
            user_doc = user_ref.get()
        
        user_data = user_doc.to_dict()
        current_balance = user_data.get('token_balance', 0)
        new_balance = current_balance + amount
        
        user_ref.update({
            'token_balance': new_balance,
            'updated_at': datetime.utcnow()
        })
        
        # Record transaction
        self._record_transaction(
            user_id,
            amount,
            'credit',
            description
        )
        
        print(f"💰 Added {amount} tokens to user {user_id}. New balance: {new_balance}")
        
        return True
    
    def update_subscription(
        self,
        user_id: str,
        plan: str,
        tokens_per_month: int
    ) -> bool:
        """
        Update user's subscription plan
        
        Args:
            user_id: Firebase user ID
            plan: Plan name (free, basic, pro, enterprise)
            tokens_per_month: Monthly token allocation
            
        Returns:
            True if successful
        """
        user_ref = self.db.collection('users').document(user_id)
        
        user_ref.update({
            'subscription_plan': plan,
            'monthly_free_tokens': tokens_per_month,
            'updated_at': datetime.utcnow()
        })
        
        # If upgrading, add tokens immediately
        if plan != 'free':
            self.add_tokens(user_id, tokens_per_month, f"Subscription: {plan}")
        
        print(f"📊 Updated subscription for user {user_id} to {plan}")
        
        return True
    
    def get_transaction_history(
        self,
        user_id: str,
        limit: int = 50
    ) -> list:
        """
        Get user's token transaction history
        
        Args:
            user_id: Firebase user ID
            limit: Maximum number of transactions to return
            
        Returns:
            List of transaction dictionaries
        """
        transactions_ref = self.db.collection('token_transactions')
        query = transactions_ref.where('user_id', '==', user_id)\
                               .order_by('timestamp', direction='DESCENDING')\
                               .limit(limit)
        
        transactions = []
        for doc in query.stream():
            transaction_data = doc.to_dict()
            transaction_data['transaction_id'] = doc.id
            transactions.append(transaction_data)
        
        return transactions
    
    def _initialize_user(self, user_id: str):
        """Initialize a new user with free tier"""
        user_ref = self.db.collection('users').document(user_id)
        
        next_refresh = datetime.utcnow() + timedelta(days=30)
        
        user_ref.set({
            'user_id': user_id,
            'token_balance': 60,
            'monthly_free_tokens': 60,
            'subscription_plan': 'free',
            'total_tokens_used': 0,
            'next_refresh': next_refresh,
            'created_at': datetime.utcnow(),
            'updated_at': datetime.utcnow()
        })
        
        # Record initial credit
        self._record_transaction(
            user_id,
            60,
            'credit',
            'Welcome bonus - Free tier'
        )
    
    def _check_monthly_refresh(self, user_id: str, user_data: Dict):
        """Check and perform monthly token refresh if needed"""
        next_refresh = user_data.get('next_refresh')
        
        if next_refresh:
            # Convert Firestore timestamp to datetime if needed
            if hasattr(next_refresh, 'replace'):
                # It's already a datetime, make it timezone-naive for comparison
                next_refresh = next_refresh.replace(tzinfo=None)
            
            if datetime.utcnow() >= next_refresh:
                # Refresh tokens
                monthly_tokens = user_data.get('monthly_free_tokens', 60)
                
                user_ref = self.db.collection('users').document(user_id)
                user_ref.update({
                    'token_balance': monthly_tokens,
                    'next_refresh': datetime.utcnow() + timedelta(days=30),
                    'updated_at': datetime.utcnow()
                })
                
                # Record transaction
                self._record_transaction(
                    user_id,
                    monthly_tokens,
                    'refresh',
                    'Monthly token refresh'
                )
                
                print(f"🔄 Refreshed tokens for user {user_id}")
    
    def _record_transaction(
        self,
        user_id: str,
        amount: int,
        transaction_type: str,
        description: str,
        job_id: Optional[str] = None
    ):
        """Record a token transaction"""
        transaction_ref = self.db.collection('token_transactions').document()
        
        transaction_ref.set({
            'user_id': user_id,
            'amount': amount,
            'type': transaction_type,
            'description': description,
            'job_id': job_id,
            'timestamp': datetime.utcnow()
        })
