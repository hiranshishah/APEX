"""
Test Configuration
==================
Shared fixtures for all test suites.
All Google API calls are mocked — no real credentials needed for tests.
"""

import pytest
import pytest_asyncio
from unittest.mock import AsyncMock, MagicMock, patch
from httpx import AsyncClient

from app.main import create_app
from app.models.task import Task, TaskPriority, TaskStatus
from app.models.schedule import CalendarEvent, EventStatus
from app.models.blueprint import WeekBlueprint, BlueprintStatus
from datetime import datetime


# ── App Fixture ─────────────────────────────────────────────────

@pytest.fixture
def app():
    """Create a test FastAPI app instance."""
    return create_app()


@pytest_asyncio.fixture
async def client(app):
    """Async HTTP test client."""
    async with AsyncClient(app=app, base_url="http://test") as ac:
        yield ac


# ── Auth Fixtures ───────────────────────────────────────────────

@pytest.fixture
def mock_user():
    """Fake JWT payload."""
    return {"sub": "test_user_123", "email": "test@example.com"}


@pytest.fixture
def auth_headers():
    """Authorization header with a fake JWT (mocked in tests)."""
    return {"Authorization": "Bearer fake_test_token"}


# ── Google API Mock Fixtures ────────────────────────────────────

@pytest.fixture
def mock_token_data():
    """Fake Google OAuth token data."""
    return {
        "access_token": "fake_access_token",
        "refresh_token": "fake_refresh_token",
        "token_uri": "https://oauth2.googleapis.com/token",
        "client_id": "fake_client_id",
        "client_secret": "fake_client_secret",
        "scopes": ["https://www.googleapis.com/auth/calendar"],
    }


@pytest.fixture
def sample_event():
    """A sample CalendarEvent for testing."""
    return CalendarEvent(
        event_id="evt_001",
        title="Team Standup",
        start=datetime(2024, 1, 15, 9, 0),
        end=datetime(2024, 1, 15, 9, 30),
        status=EventStatus.CONFIRMED,
    )


@pytest.fixture
def sample_task():
    """A sample Task for testing."""
    return Task(
        task_id="task_001",
        title="Prepare quarterly report",
        priority=TaskPriority.HIGH,
        status=TaskStatus.PENDING,
        estimated_minutes=60,
    )


@pytest.fixture
def sample_blueprint():
    """A sample WeekBlueprint for testing."""
    return WeekBlueprint(
        user_id="test_user_123",
        week_start=datetime(2024, 1, 15),
        week_end=datetime(2024, 1, 22),
        status=BlueprintStatus.ACTIVE,
    )


# ── Firestore Mock ──────────────────────────────────────────────

@pytest.fixture
def mock_firestore():
    """Mock FirestoreService — no real DB calls."""
    mock = AsyncMock()
    mock.get_google_tokens.return_value = {
        "access_token": "fake_access_token",
        "refresh_token": "fake_refresh_token",
        "token_uri": "https://oauth2.googleapis.com/token",
        "client_id": "fake_client_id",
        "client_secret": "fake_client_secret",
        "scopes": [],
    }
    mock.get_tasks.return_value = []
    mock.get_patterns.return_value = []
    mock.get_active_blueprint.return_value = None
    mock.get_blueprints.return_value = []
    return mock
