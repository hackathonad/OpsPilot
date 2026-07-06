from fastapi import APIRouter, Depends, status
from app.schemas.user import UserResponse
from app.core.security import get_current_active_user, UserPlaceholder

router = APIRouter()

@router.post("/login", status_code=status.HTTP_200_OK)
async def login_placeholder():
    """
    Placeholder authentication endpoint.
    Returns dummy token payload.
    """
    return {
        "success": True,
        "access_token": "placeholder_access_token_jwt",
        "token_type": "bearer",
        "expires_in": 3600
    }

@router.post("/logout", status_code=status.HTTP_200_OK)
async def logout_placeholder():
    """
    Placeholder logout endpoint.
    """
    return {
        "success": True,
        "message": "Successfully logged out (placeholder)"
    }

@router.get("/me", response_model=UserResponse)
async def get_me(current_user: UserPlaceholder = Depends(get_current_active_user)):
    """
    Retrieves the currently authenticated user placeholder.
    """
    return UserResponse(
        email=current_user.email,
        full_name="Admin User",
        role=current_user.role,
        is_active=current_user.is_active,
        id=current_user.id,
        created_at="2026-01-01T00:00:00",
        updated_at="2026-01-01T00:00:00"
    )
