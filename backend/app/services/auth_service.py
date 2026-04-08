"""
Auth Service
============
Firebase Authentication + Google OAuth helpers.

Flow:
  1. User hits GET /auth/google  ->  redirected to Google consent screen
  2. Google redirects to /auth/google/callback with ?code=...
  3. We exchange the code for tokens, store in Firestore, issue our JWT
  4. Frontend uses JWT for all subsequent API calls
"""

import logging
from datetime import datetime, timedelta

from google.oauth2 import id_token
from google.auth.transport import requests as google_requests
from google_auth_oauthlib.flow import Flow
from jose import JWTError, jwt

from app.config import get_settings
from app.services.firestore_service import FirestoreService

logger = logging.getLogger(__name__)

# Google API scopes we need
GOOGLE_SCOPES = [
    "openid",
    "https://www.googleapis.com/auth/userinfo.email",
    "https://www.googleapis.com/auth/userinfo.profile",
    "https://www.googleapis.com/auth/calendar",
    "https://www.googleapis.com/auth/gmail.readonly",
    "https://www.googleapis.com/auth/gmail.send",
    "https://www.googleapis.com/auth/tasks",
]


class AuthService:
    """Handles Google OAuth2 and JWT token management."""

    def __init__(self, firestore: FirestoreService) -> None:
        self._firestore = firestore
        self._settings = get_settings()

    # -- OAuth Flow --

    def build_oauth_flow(self) -> Flow:
        """Create a Google OAuth2 flow for the consent screen redirect."""
        return Flow.from_client_config(
            client_config={
                "web": {
                    "client_id": self._settings.google_client_id,
                    "client_secret": self._settings.google_client_secret,
                    "auth_uri": "https://accounts.google.com/o/oauth2/auth",
                    "token_uri": "https://oauth2.googleapis.com/token",
                    "redirect_uris": [self._settings.google_redirect_uri],
                }
            },
            scopes=GOOGLE_SCOPES,
            redirect_uri=self._settings.google_redirect_uri,
        )

    def get_auth_url(self) -> tuple[str, str]:
        """Return (auth_url, state) for the OAuth consent screen."""
        flow = self.build_oauth_flow()
        auth_url, state = flow.authorization_url(
            access_type="offline",
            include_granted_scopes="true",
            prompt="consent",
        )
        return auth_url, state

    async def handle_oauth_callback(self, code: str) -> dict:
        """
        Exchange the OAuth code for tokens.
        Returns user info dict with our JWT attached.
        """
        flow = self.build_oauth_flow()
        flow.fetch_token(code=code)

        credentials = flow.credentials

        # Verify the ID token and extract user profile
        user_info = id_token.verify_oauth2_token(
            credentials.id_token,
            google_requests.Request(),
            self._settings.google_client_id,
        )

        user_id = user_info["sub"]

        # Store Google tokens in Firestore for later API calls
        await self._firestore.save_google_tokens(
            user_id,
            {
                "access_token": credentials.token,
                "refresh_token": credentials.refresh_token,
                "token_uri": credentials.token_uri,
                "client_id": credentials.client_id,
                "client_secret": credentials.client_secret,
                "scopes": list(credentials.scopes or []),
            },
        )

        # Issue our own short-lived JWT
        apex_jwt = self._create_jwt(user_id, user_info.get("email", ""))

        return {
            "user_id": user_id,
            "email": user_info.get("email"),
            "name": user_info.get("name"),
            "picture": user_info.get("picture"),
            "access_token": apex_jwt,
        }

    # -- JWT Helpers --

    def _create_jwt(self, user_id: str, email: str) -> str:
        """Create a signed JWT valid for access_token_expire_minutes."""
        expire = datetime.utcnow() + timedelta(
            minutes=self._settings.access_token_expire_minutes
        )
        payload = {"sub": user_id, "email": email, "exp": expire}
        return jwt.encode(
            payload, self._settings.secret_key, algorithm=self._settings.algorithm
        )

    def verify_jwt(self, token: str) -> dict:
        """
        Verify and decode an APEX JWT.
        Raises JWTError if invalid or expired.
        """
        try:
            payload = jwt.decode(
                token,
                self._settings.secret_key,
                algorithms=[self._settings.algorithm],
            )
            return payload
        except JWTError as exc:
            logger.warning("Invalid JWT: %s", exc)
            raise
