"""
Task Agent
==========
Creates, updates, and prioritises tasks.
Syncs with Google Tasks, extracts commitments from Gmail, and sends emails.
"""

from datetime import datetime
from typing import Any

from app.agents.base_agent import BaseAgent
from app.models.agent import AgentName
from app.models.task import Task, Commitment, CommitmentSource, TaskPriority
from app.services.firestore_service import FirestoreService
from app.tools.google_tasks import GoogleTasksTool
from app.tools.gmail_tool import GmailTool


class TaskAgent(BaseAgent):
    """Agent responsible for task management, commitment extraction, and email."""

    def __init__(self, user_id: str, token_data: dict, firestore: FirestoreService) -> None:
        self._user_id = user_id
        self._firestore = firestore
        self._google_tasks = GoogleTasksTool(token_data)
        self._gmail = GmailTool(token_data)
        super().__init__()

    @property
    def name(self) -> AgentName:
        return AgentName.TASK

    @property
    def system_prompt(self) -> str:
        today = datetime.utcnow().strftime("%A, %B %d, %Y")
        return (
            "You are APEX's Task & Email Agent. You manage tasks and send emails.\n\n"
            f"TODAY is {today}.\n\n"
            "CAPABILITIES:\n"
            "1. Create, update, and list tasks (synced to Google Tasks)\n"
            "2. Scan emails for commitments and auto-create tasks\n"
            "3. SEND emails on behalf of the user via Gmail\n\n"
            "CRITICAL RULES:\n"
            "- When the user asks to send an email, IMMEDIATELY call send_email.\n"
            "- Compose a professional, friendly email body based on the context.\n"
            "- If the user doesn't provide a recipient email address, ask for it.\n"
            "- If the user says 'email [name]', compose and send the email right away.\n"
            "- When creating tasks, always assign a priority and estimated duration.\n"
            "- When asked about pending tasks, call get_tasks immediately.\n"
            "- Do NOT say you cannot send emails. You CAN send emails using the send_email tool.\n"
        )

    @property
    def tool_declarations(self) -> list[dict]:
        return [
            {
                "name": "create_task",
                "description": "Create a new task and sync it to Google Tasks.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "title":              {"type": "string"},
                        "description":        {"type": "string"},
                        "priority":           {"type": "string", "enum": ["low", "medium", "high", "urgent"]},
                        "due_date":           {"type": "string", "description": "ISO datetime or null"},
                        "estimated_minutes":  {"type": "integer"},
                        "tags":               {"type": "array", "items": {"type": "string"}},
                    },
                    "required": ["title"],
                },
            },
            {
                "name": "get_tasks",
                "description": "Retrieve all tasks, optionally filtered by status. Call this when user asks about their tasks.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "status": {"type": "string", "enum": ["pending", "in_progress", "done", "deferred", "all"]},
                    },
                },
            },
            {
                "name": "update_task_status",
                "description": "Mark a task as done, in_progress, or deferred.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "task_id": {"type": "string"},
                        "status":  {"type": "string", "enum": ["pending", "in_progress", "done", "deferred"]},
                    },
                    "required": ["task_id", "status"],
                },
            },
            {
                "name": "scan_emails_for_commitments",
                "description": "Scan recent emails and extract any commitments or promises made.",
                "parameters": {"type": "object", "properties": {}},
            },
            {
                "name": "send_email",
                "description": "Send an email via Gmail on behalf of the user. Use this when the user asks to send, compose, or draft an email.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "to":      {"type": "string", "description": "Recipient email address (comma-separated for multiple)"},
                        "subject": {"type": "string", "description": "Email subject line"},
                        "body":    {"type": "string", "description": "Email body text (plain text)"},
                        "cc":      {"type": "string", "description": "CC recipients (optional, comma-separated)"},
                        "bcc":     {"type": "string", "description": "BCC recipients (optional, comma-separated)"},
                    },
                    "required": ["to", "subject", "body"],
                },
            },
        ]

    async def execute_tool(self, tool_name: str, args: dict) -> Any:

        if tool_name == "create_task":
            due = datetime.fromisoformat(args["due_date"]) if args.get("due_date") else None
            task = Task(
                title=args["title"],
                description=args.get("description", ""),
                priority=TaskPriority(args.get("priority", "medium")),
                due_date=due,
                estimated_minutes=args.get("estimated_minutes", 30),
                tags=args.get("tags", []),
            )
            # Sync to Google Tasks
            google_task_id = self._google_tasks.create_task(task)
            task.google_task_id = google_task_id
            # Save to Firestore
            await self._firestore.save_task(self._user_id, task)
            return {"task_id": task.task_id, "google_task_id": google_task_id, "title": task.title}

        if tool_name == "get_tasks":
            status = args.get("status")
            tasks = await self._firestore.get_tasks(
                self._user_id, status=None if status == "all" else status
            )
            return [t.model_dump(mode="json") for t in tasks]

        if tool_name == "update_task_status":
            await self._firestore.update_task_status(
                self._user_id, args["task_id"], args["status"]
            )
            return {"updated": True, "task_id": args["task_id"], "status": args["status"]}

        if tool_name == "scan_emails_for_commitments":
            emails = self._gmail.get_recent_emails(max_results=15)
            # Return email subjects + snippets for Gemini to analyse
            return [
                {"subject": e.get("subject", ""), "snippet": e.get("snippet", ""), "body": e.get("body", "")[:500]}
                for e in emails if e
            ]

        if tool_name == "send_email":
            result = self._gmail.send_email(
                to=args["to"],
                subject=args["subject"],
                body=args["body"],
                cc=args.get("cc", ""),
                bcc=args.get("bcc", ""),
            )
            return result

        return {"error": f"Unknown tool: {tool_name}"}
