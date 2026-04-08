"""
Google Tasks Tool
=================
Syncs APEX tasks with Google Tasks (free API).
"""

import logging
from datetime import datetime

from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

from app.models.task import Task, TaskStatus

logger = logging.getLogger(__name__)

APEX_TASKLIST_TITLE = "APEX Tasks"


class GoogleTasksTool:
    """Create, read, update Google Tasks for a user."""

    def __init__(self, token_data: dict) -> None:
        creds = Credentials(
            token=token_data["access_token"],
            refresh_token=token_data.get("refresh_token"),
            token_uri=token_data["token_uri"],
            client_id=token_data["client_id"],
            client_secret=token_data["client_secret"],
            scopes=token_data.get("scopes"),
        )
        self._service = build("tasks", "v1", credentials=creds)
        self._tasklist_id = self._get_or_create_apex_tasklist()

    # ── Task List Management ────────────────────────────────────

    def _get_or_create_apex_tasklist(self) -> str:
        """Find the APEX task list or create it if it doesn't exist."""
        try:
            result = self._service.tasklists().list().execute()
            for tl in result.get("items", []):
                if tl.get("title") == APEX_TASKLIST_TITLE:
                    return tl["id"]

            # Not found — create it
            created = self._service.tasklists().insert(
                body={"title": APEX_TASKLIST_TITLE}
            ).execute()
            logger.info("Created APEX task list: %s", created["id"])
            return created["id"]
        except HttpError as exc:
            logger.error("Could not get/create task list: %s", exc)
            return "@default"

    # ── CRUD ────────────────────────────────────────────────────

    def create_task(self, task: Task) -> str | None:
        """
        Push an APEX task to Google Tasks.
        Returns the Google Task ID or None on failure.
        """
        body: dict = {
            "title": task.title,
            "notes": task.description,
            "status": "needsAction",
        }
        if task.due_date:
            body["due"] = task.due_date.strftime("%Y-%m-%dT%H:%M:%S.000Z")

        try:
            created = (
                self._service.tasks()
                .insert(tasklist=self._tasklist_id, body=body)
                .execute()
            )
            logger.info("Created Google Task '%s': %s", task.title, created["id"])
            return created["id"]
        except HttpError as exc:
            logger.error("Failed to create Google Task '%s': %s", task.title, exc)
            return None

    def get_tasks(self) -> list[dict]:
        """Return all tasks from the APEX task list."""
        try:
            result = (
                self._service.tasks()
                .list(tasklist=self._tasklist_id, showCompleted=True)
                .execute()
            )
            return result.get("items", [])
        except HttpError as exc:
            logger.error("Failed to fetch Google Tasks: %s", exc)
            return []

    def complete_task(self, google_task_id: str) -> bool:
        """Mark a Google Task as completed."""
        try:
            self._service.tasks().patch(
                tasklist=self._tasklist_id,
                task=google_task_id,
                body={"status": "completed"},
            ).execute()
            return True
        except HttpError as exc:
            logger.error("Failed to complete task %s: %s", google_task_id, exc)
            return False

    def delete_task(self, google_task_id: str) -> bool:
        """Delete a task from Google Tasks."""
        try:
            self._service.tasks().delete(
                tasklist=self._tasklist_id, task=google_task_id
            ).execute()
            return True
        except HttpError as exc:
            logger.error("Failed to delete task %s: %s", google_task_id, exc)
            return False
