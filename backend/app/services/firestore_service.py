"""
Firestore Service
=================
All database operations against Google Cloud Firestore (free Spark plan).

Collection layout:
  users/{uid}/blueprints/{blueprint_id}
  users/{uid}/tasks/{task_id}
  users/{uid}/commitments/{commitment_id}
  users/{uid}/patterns/{pattern_id}
  users/{uid}/tokens                        ← OAuth token doc
  users/{uid}/conversations/{conv_id}
"""

import logging
from datetime import datetime
from typing import Any

import firebase_admin
from firebase_admin import credentials, firestore
from google.cloud.firestore_v1 import AsyncClient

from app.config import get_settings
from app.models.blueprint import WeekBlueprint, PatternInsight
from app.models.task import Task, Commitment

logger = logging.getLogger(__name__)


class FirestoreService:
    """
    Async wrapper around Firestore.

    Uses firebase-admin's async Firestore client so all calls are
    non-blocking and fit naturally into FastAPI's async handlers.
    """

    def __init__(self) -> None:
        settings = get_settings()
        self._db: AsyncClient = self._init_firestore(settings)

    # ── Initialisation ──────────────────────────────────────────

    @staticmethod
    def _init_firestore(settings) -> AsyncClient:
        """Initialise Firebase Admin SDK once and return async Firestore client."""
        if not firebase_admin._apps:
            if settings.firebase_credentials_path:
                cred = credentials.Certificate(settings.firebase_credentials_path)
            else:
                # Use Application Default Credentials (works on Cloud Run automatically)
                cred = credentials.ApplicationDefault()
            firebase_admin.initialize_app(cred, {"projectId": settings.google_project_id})
        return firestore.AsyncClient(project=settings.google_project_id)

    # ── OAuth Token Storage ─────────────────────────────────────

    async def save_google_tokens(self, user_id: str, token_data: dict) -> None:
        """Persist Google OAuth tokens (Calendar, Gmail, Tasks) for a user."""
        doc_ref = self._db.collection("users").document(user_id).collection("tokens").document("google")
        await doc_ref.set({**token_data, "updated_at": datetime.utcnow()})
        logger.info("Saved Google tokens for user %s", user_id)

    async def get_google_tokens(self, user_id: str) -> dict | None:
        """Retrieve stored Google OAuth tokens for a user."""
        doc_ref = self._db.collection("users").document(user_id).collection("tokens").document("google")
        doc = await doc_ref.get()
        return doc.to_dict() if doc.exists else None

    # ── Blueprint CRUD ──────────────────────────────────────────

    async def save_blueprint(self, blueprint: WeekBlueprint) -> None:
        """Create or overwrite a week blueprint."""
        doc_ref = (
            self._db.collection("users")
            .document(blueprint.user_id)
            .collection("blueprints")
            .document(blueprint.blueprint_id)
        )
        await doc_ref.set(blueprint.model_dump(mode="json"))
        logger.info("Saved blueprint %s for user %s", blueprint.blueprint_id, blueprint.user_id)

    async def get_active_blueprint(self, user_id: str) -> WeekBlueprint | None:
        """Return the currently active blueprint for a user, if any."""
        query = (
            self._db.collection("users")
            .document(user_id)
            .collection("blueprints")
            .where("status", "==", "active")
            .limit(1)
        )
        docs = query.stream()
        async for doc in docs:
            return WeekBlueprint(**doc.to_dict())
        return None

    async def get_blueprints(self, user_id: str, limit: int = 10) -> list[WeekBlueprint]:
        """Return the most recent blueprints for a user (newest first)."""
        query = (
            self._db.collection("users")
            .document(user_id)
            .collection("blueprints")
            .order_by("created_at", direction=firestore.Query.DESCENDING)
            .limit(limit)
        )
        blueprints: list[WeekBlueprint] = []
        async for doc in query.stream():
            blueprints.append(WeekBlueprint(**doc.to_dict()))
        return blueprints

    # ── Task CRUD ───────────────────────────────────────────────

    async def save_task(self, user_id: str, task: Task) -> None:
        """Create or update a task."""
        doc_ref = (
            self._db.collection("users")
            .document(user_id)
            .collection("tasks")
            .document(task.task_id)
        )
        await doc_ref.set(task.model_dump(mode="json"))

    async def get_tasks(self, user_id: str, status: str | None = None) -> list[Task]:
        """Return all tasks for a user, optionally filtered by status."""
        col = self._db.collection("users").document(user_id).collection("tasks")
        query = col.where("status", "==", status) if status else col
        tasks: list[Task] = []
        async for doc in query.stream():
            tasks.append(Task(**doc.to_dict()))
        return tasks

    async def update_task_status(self, user_id: str, task_id: str, status: str) -> None:
        """Update only the status field of a task."""
        doc_ref = (
            self._db.collection("users")
            .document(user_id)
            .collection("tasks")
            .document(task_id)
        )
        await doc_ref.update({"status": status, "updated_at": datetime.utcnow()})

    # ── Commitment Storage ──────────────────────────────────────

    async def save_commitment(self, user_id: str, commitment: Commitment) -> None:
        """Store a commitment extracted from email or chat."""
        doc_ref = (
            self._db.collection("users")
            .document(user_id)
            .collection("commitments")
            .document(commitment.commitment_id)
        )
        await doc_ref.set(commitment.model_dump(mode="json"))

    async def get_commitments(self, user_id: str) -> list[Commitment]:
        """Return all unresolved commitments for a user."""
        query = (
            self._db.collection("users")
            .document(user_id)
            .collection("commitments")
            .where("task_id", "==", None)
        )
        commitments: list[Commitment] = []
        async for doc in query.stream():
            commitments.append(Commitment(**doc.to_dict()))
        return commitments

    # ── Pattern Storage ─────────────────────────────────────────

    async def save_pattern(self, user_id: str, pattern: PatternInsight) -> None:
        """Upsert a learned behavioural pattern."""
        doc_ref = (
            self._db.collection("users")
            .document(user_id)
            .collection("patterns")
            .document(pattern.insight_id)
        )
        await doc_ref.set(pattern.model_dump(mode="json"))

    async def get_patterns(self, user_id: str) -> list[PatternInsight]:
        """Return all learned patterns for a user."""
        col = self._db.collection("users").document(user_id).collection("patterns")
        patterns: list[PatternInsight] = []
        async for doc in col.stream():
            patterns.append(PatternInsight(**doc.to_dict()))
        return patterns

    # ── Generic Helper ──────────────────────────────────────────

    async def set_document(self, path: str, data: dict[str, Any]) -> None:
        """Write arbitrary data to a Firestore path (slash-separated)."""
        parts = path.split("/")
        doc_ref = self._db.document(*parts)
        await doc_ref.set(data)
