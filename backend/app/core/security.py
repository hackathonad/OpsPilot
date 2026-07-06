from typing import Optional
from fastapi import Depends, Header, status
from app.core.exceptions import AuthException

class UserPlaceholder:
    def __init__(self, id: int = 1, email: str = "guest@opspilot.ai", role: str = "admin", is_active: bool = True):
        self.id = id
        self.email = email
        self.role = role
        self.is_active = is_active

def verify_token(authorization: Optional[str] = Header(None)) -> str:
    """
    Placeholder token verification structure.
    Checks for the presence of Bearer authorization header.
    Does not validate payload signature or database records.
    """
    if not authorization:
        # For foundation/testing purposes, allow anonymous fallback if header missing in local run.
        # But raise exception if header is invalid.
        return "guest_token_placeholder"
    
    parts = authorization.split()
    if len(parts) != 2 or parts[0].lower() != "bearer":
        raise AuthException("Invalid authorization header format. Expected Bearer token.")
        
    return parts[1]

def get_current_user(token: str = Depends(verify_token)) -> UserPlaceholder:
    """
    Placeholder dependency to extract current user.
    Returns a default placeholder User representation.
    """
    # In a real environment, query User model by subject claims in token
    return UserPlaceholder()

def get_current_active_user(current_user: UserPlaceholder = Depends(get_current_user)) -> UserPlaceholder:
    """
    Placeholder dependency checking if current user is active.
    """
    if not current_user.is_active:
        raise AuthException("Inactive user account")
    return current_user

def hash_password(password: str) -> str:
    """
    Placeholder password hashing.
    """
    return f"hashed_{password}"

def verify_password(plain_password: str, hashed_password: str) -> bool:
    """
    Placeholder password verification.
    """
    return f"hashed_{plain_password}" == hashed_password
