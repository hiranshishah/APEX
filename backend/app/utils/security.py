"""
Security Utilities
==================
JWT verification dependency for FastAPI routes.
Used as: `user = Depends(get_current_user)`
"""

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jose import JWTError

from app.services.auth_service import AuthService
from app.services.firestore_service import FirestoreService

bearer_scheme = HTTPBearer()

# Shared service instances (initialised once)
_firestore = FirestoreService()
_auth = AuthService(_firestore)


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme),
) -> dict:
    """
    FastAPI dependency — validates the Bearer JWT and returns the user payload.
    Raises 401 if token is missing, invalid, or expired.
    """
    try:
        payload = _auth.verify_jwt(credentials.credentials)
        return payload
    except JWTError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
            headers={"WWW-Authenticate": "Bearer"},
        )


def get_firestore() -> FirestoreService:
    """Dependency — return the shared Firestore service instance."""
    return _firestore


def get_auth_service() -> AuthService:
    """Dependency — return the shared Auth service instance."""
    return _auth
