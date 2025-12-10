import firebase_admin
from firebase_admin import credentials, auth, firestore
from config import settings
import os


_firebase_app = None
_firestore_client = None


def initialize_firebase():
    """Initialize Firebase Admin SDK"""
    global _firebase_app, _firestore_client
    
    if _firebase_app is not None:
        return _firebase_app
    
    # Check if credentials file exists
    if not os.path.exists(settings.FIREBASE_CREDENTIALS_PATH):
        raise FileNotFoundError(
            f"Firebase credentials not found at {settings.FIREBASE_CREDENTIALS_PATH}. "
            "Please download your service account key from Firebase Console."
        )
    
    # Initialize Firebase
    cred = credentials.Certificate(settings.FIREBASE_CREDENTIALS_PATH)
    _firebase_app = firebase_admin.initialize_app(cred)
    _firestore_client = firestore.client()
    
    return _firebase_app


def get_firestore_client():
    """Get Firestore client instance"""
    global _firestore_client
    
    if _firestore_client is None:
        initialize_firebase()
    
    return _firestore_client


def verify_firebase_token(id_token: str) -> dict:
    """Verify Firebase ID token and return user info"""
    try:
        decoded_token = auth.verify_id_token(id_token)
        return {
            "uid": decoded_token["uid"],
            "email": decoded_token.get("email"),
            "email_verified": decoded_token.get("email_verified", False)
        }
    except Exception as e:
        raise ValueError(f"Invalid token: {str(e)}")


def get_user_by_uid(uid: str):
    """Get user information by UID"""
    try:
        user = auth.get_user(uid)
        return {
            "uid": user.uid,
            "email": user.email,
            "display_name": user.display_name,
            "photo_url": user.photo_url,
            "email_verified": user.email_verified
        }
    except Exception as e:
        raise ValueError(f"User not found: {str(e)}")
