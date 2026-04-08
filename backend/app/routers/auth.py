"""
Auth Router
===========
Google OAuth2 login flow endpoints.
After successful login, redirects back to the frontend with auth params.
"""

import urllib.parse

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import RedirectResponse

from app.config import get_settings
from app.services.auth_service import AuthService
from app.utils.security import get_auth_service

router = APIRouter(prefix="/auth", tags=["auth"])

# Frontend URL — where to redirect after login
FRONTEND_URL = "https://apex-492506.web.app"


@router.get("/google")
async def google_login(auth: AuthService = Depends(get_auth_service)):
    """Redirect user to Google consent screen."""
    auth_url, _ = auth.get_auth_url()
    return RedirectResponse(url=auth_url)


@router.get("/google/callback")
async def google_callback(
    code: str,
    auth: AuthService = Depends(get_auth_service),
):
    """
    Handle Google's redirect after the user grants permission.
    Redirects to frontend with user data in URL hash (not query params,
    so tokens stay client-side and aren't logged by servers).
    """
    try:
        user_data = await auth.handle_oauth_callback(code)

        # Build fragment with auth data
        fragment = urllib.parse.urlencode({
            "user_id": user_data["user_id"],
            "token": user_data["access_token"],
            "name": user_data.get("name", ""),
            "email": user_data.get("email", ""),
            "picture": user_data.get("picture", ""),
        })

        return RedirectResponse(url=f"{FRONTEND_URL}/#/auth-callback?{fragment}")

    except Exception as exc:
        # Redirect to frontend with error
        return RedirectResponse(url=f"{FRONTEND_URL}/#/auth-error?message={urllib.parse.quote(str(exc))}")
