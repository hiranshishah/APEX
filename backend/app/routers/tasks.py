"""
Tasks Router
============
REST endpoints for task and commitment management.
"""

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from app.models.task import Task, TaskPriority, TaskStatus
from app.services.firestore_service import FirestoreService
from app.tools.google_tasks import GoogleTasksTool
from app.utils.security import get_current_user, get_firestore

router = APIRouter(prefix="/tasks", tags=["tasks"])


class CreateTaskRequest(BaseModel):
    title: str
    description: str = ""
    priority: TaskPriority = TaskPriority.MEDIUM
    due_date: str | None = None
    estimated_minutes: int = 30
    tags: list[str] = []


class UpdateTaskStatusRequest(BaseModel):
    status: TaskStatus


# ── CRUD ────────────────────────────────────────────────────────

@router.get("")
async def list_tasks(
    status: str | None = None,
    user: dict = Depends(get_current_user),
    firestore: FirestoreService = Depends(get_firestore),
) -> list[Task]:
    """Return all tasks for the current user, optionally filtered by status."""
    return await firestore.get_tasks(user["sub"], status=status)


@router.post("")
async def create_task(
    request: CreateTaskRequest,
    user: dict = Depends(get_current_user),
    firestore: FirestoreService = Depends(get_firestore),
) -> Task:
    """Create a new task and sync it to Google Tasks."""
    from datetime import datetime

    user_id = user["sub"]
    token_data = await firestore.get_google_tokens(user_id)

    due = datetime.fromisoformat(request.due_date) if request.due_date else None
    task = Task(
        title=request.title,
        description=request.description,
        priority=request.priority,
        due_date=due,
        estimated_minutes=request.estimated_minutes,
        tags=request.tags,
    )

    # Sync to Google Tasks if user is connected
    if token_data:
        google_tasks = GoogleTasksTool(token_data)
        google_task_id = google_tasks.create_task(task)
        task.google_task_id = google_task_id

    await firestore.save_task(user_id, task)
    return task


@router.patch("/{task_id}/status")
async def update_task_status(
    task_id: str,
    request: UpdateTaskStatusRequest,
    user: dict = Depends(get_current_user),
    firestore: FirestoreService = Depends(get_firestore),
) -> dict:
    """Update the status of a task."""
    await firestore.update_task_status(user["sub"], task_id, request.status.value)
    return {"updated": True, "task_id": task_id, "status": request.status}


@router.get("/commitments")
async def list_commitments(
    user: dict = Depends(get_current_user),
    firestore: FirestoreService = Depends(get_firestore),
):
    """Return all unresolved commitments extracted from emails."""
    return await firestore.get_commitments(user["sub"])
