"""
Integration Tests — Chat API
=============================
Tests for REST and WebSocket chat endpoints.
All external services (Firestore, Gemini, Google APIs) are mocked.
"""

import json
import pytest
import pytest_asyncio
from unittest.mock import AsyncMock, patch, MagicMock
from httpx import AsyncClient

from app.main import create_app
from app.models.agent import AgentEvent, AgentEventType, AgentName


@pytest_asyncio.fixture
async def client():
    app = create_app()
    async with AsyncClient(app=app, base_url="http://test") as ac:
        yield ac


@pytest.fixture
def mock_auth():
    """Mock JWT verification to always return a valid user."""
    with patch("app.utils.security.AuthService.verify_jwt") as mock:
        mock.return_value = {"sub": "user_123", "email": "test@apex.com"}
        yield mock


@pytest.fixture
def mock_firestore_service():
    """Mock FirestoreService for all tests."""
    with patch("app.utils.security._firestore") as mock_fs:
        mock_fs.get_google_tokens = AsyncMock(return_value={
            "access_token": "fake",
            "refresh_token": "fake",
            "token_uri": "https://oauth2.googleapis.com/token",
            "client_id": "fake",
            "client_secret": "fake",
            "scopes": [],
        })
        mock_fs.get_tasks = AsyncMock(return_value=[])
        mock_fs.get_patterns = AsyncMock(return_value=[])
        mock_fs.set_document = AsyncMock()
        yield mock_fs


class TestHealthEndpoints:
    @pytest.mark.asyncio
    async def test_health_check_returns_200(self, client):
        response = await client.get("/health")
        assert response.status_code == 200
        assert response.json()["status"] == "ok"

    @pytest.mark.asyncio
    async def test_root_returns_api_name(self, client):
        response = await client.get("/")
        assert response.status_code == 200
        assert "APEX" in response.json()["name"]


class TestChatRestEndpoint:
    @pytest.mark.asyncio
    async def test_chat_requires_auth(self, client):
        """Unauthenticated requests should return 403."""
        response = await client.post("/chat", json={"message": "Hello"})
        assert response.status_code == 403

    @pytest.mark.asyncio
    async def test_chat_returns_response(self, client, mock_auth, mock_firestore_service):
        """Authenticated chat request returns agent events."""
        mock_event = AgentEvent(
            event_type=AgentEventType.RESPONSE,
            agent=AgentName.ORCHESTRATOR,
            message="Hello! How can I help you today?",
        )

        with patch("app.routers.chat.Orchestrator") as mock_orch_class:
            mock_orch = MagicMock()
            mock_orch_class.return_value = mock_orch

            async def fake_handle(msg):
                yield mock_event

            mock_orch.handle = fake_handle

            response = await client.post(
                "/chat",
                json={"message": "Hello"},
                headers={"Authorization": "Bearer fake_token"},
            )

        assert response.status_code == 200
        data = response.json()
        assert "response" in data
        assert "events" in data

    @pytest.mark.asyncio
    async def test_chat_handles_empty_message(self, client, mock_auth, mock_firestore_service):
        """Empty messages should still be handled gracefully."""
        with patch("app.routers.chat.Orchestrator") as mock_orch_class:
            mock_orch = MagicMock()
            mock_orch_class.return_value = mock_orch

            async def fake_handle(msg):
                yield AgentEvent(
                    event_type=AgentEventType.RESPONSE,
                    agent=AgentName.ORCHESTRATOR,
                    message="How can I help?",
                )

            mock_orch.handle = fake_handle

            response = await client.post(
                "/chat",
                json={"message": ""},
                headers={"Authorization": "Bearer fake_token"},
            )

        assert response.status_code == 200


class TestSimulationEndpoints:
    @pytest.mark.asyncio
    async def test_get_active_blueprint_no_blueprint(self, client, mock_auth, mock_firestore_service):
        mock_firestore_service.get_active_blueprint = AsyncMock(return_value=None)

        response = await client.get(
            "/simulation/blueprints/active",
            headers={"Authorization": "Bearer fake_token"},
        )
        assert response.status_code == 200
        assert "message" in response.json()

    @pytest.mark.asyncio
    async def test_get_blueprints_returns_list(self, client, mock_auth, mock_firestore_service):
        mock_firestore_service.get_blueprints = AsyncMock(return_value=[])

        response = await client.get(
            "/simulation/blueprints",
            headers={"Authorization": "Bearer fake_token"},
        )
        assert response.status_code == 200
        assert isinstance(response.json(), list)


class TestTasksEndpoints:
    @pytest.mark.asyncio
    async def test_list_tasks_returns_empty(self, client, mock_auth, mock_firestore_service):
        response = await client.get(
            "/tasks",
            headers={"Authorization": "Bearer fake_token"},
        )
        assert response.status_code == 200
        assert response.json() == []
