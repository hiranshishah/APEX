"""
Chat Router
===========
WebSocket endpoint — streams agent events to the frontend in real time.

Each message sent by the frontend triggers the Orchestrator,
which routes to the right agent(s) and streams back AgentEvents
as JSON lines over the WebSocket.

Also exposes a REST POST /chat for clients that prefer HTTP.
"""

import json
import logging
from datetime import datetime

from fastapi import APIRouter, Depends, WebSocket, WebSocketDisconnect, HTTPException
from pydantic import BaseModel

from app.agents.orchestrator import Orchestrator
from app.models.agent import AgentEvent, AgentEventType
from app.services.firestore_service import FirestoreService
from app.utils.security import get_current_user, get_firestore

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/chat", tags=["chat"])


class ChatRequest(BaseModel):
    message: str


# ── WebSocket ───────────────────────────────────────────────────

@router.websocket("/ws/{user_id}")
async def chat_websocket(
    websocket: WebSocket,
    user_id: str,
    firestore: FirestoreService = Depends(get_firestore),
):
    """
    WebSocket endpoint for real-time agent streaming.

    Frontend connects once and sends JSON: {"message": "..."}.
    APEX streams back AgentEvent JSON objects as they happen.
    Connection stays open for the session.
    """
    await websocket.accept()
    logger.info("WebSocket connected: user %s", user_id)

    try:
        while True:
            # Wait for a message from the frontend
            raw = await websocket.receive_text()
            data = json.loads(raw)
            message = data.get("message", "").strip()

            if not message:
                continue

            # Retrieve the user's Google tokens from Firestore
            token_data = await firestore.get_google_tokens(user_id)
            if not token_data:
                await websocket.send_text(
                    AgentEvent(
                        event_type=AgentEventType.ERROR,
                        agent="orchestrator",
                        message="Google account not connected. Please sign in first.",
                    ).model_dump_json()
                )
                continue

            # Save message to conversation history
            await _save_conversation_turn(firestore, user_id, "user", message)

            # Run orchestrator and stream events
            orchestrator = Orchestrator(user_id, token_data, firestore)
            full_response = ""

            async for event in orchestrator.handle(message):
                await websocket.send_text(event.model_dump_json())
                if event.event_type == AgentEventType.RESPONSE:
                    full_response += event.message

            # Save assistant response
            if full_response:
                await _save_conversation_turn(firestore, user_id, "assistant", full_response)

    except WebSocketDisconnect:
        logger.info("WebSocket disconnected: user %s", user_id)
    except Exception as exc:
        logger.error("WebSocket error for user %s: %s", user_id, exc)
        try:
            await websocket.send_text(
                AgentEvent(
                    event_type=AgentEventType.ERROR,
                    agent="orchestrator",
                    message=f"An error occurred: {exc}",
                ).model_dump_json()
            )
        except Exception:
            pass


# ── REST Fallback ───────────────────────────────────────────────

@router.post("")
async def chat_rest(
    request: ChatRequest,
    user: dict = Depends(get_current_user),
    firestore: FirestoreService = Depends(get_firestore),
):
    """
    REST fallback for clients that can't use WebSockets.
    Collects all agent events and returns them together.
    """
    user_id = user["sub"]
    token_data = await firestore.get_google_tokens(user_id)
    if not token_data:
        raise HTTPException(status_code=400, detail="Google account not connected")

    orchestrator = Orchestrator(user_id, token_data, firestore)
    events = []
    final_response = ""

    async for event in orchestrator.handle(request.message):
        events.append(event.model_dump(mode="json"))
        if event.event_type == AgentEventType.RESPONSE:
            final_response += event.message

    return {"response": final_response, "events": events}


# ── Conversation History ────────────────────────────────────────

async def _save_conversation_turn(
    firestore: FirestoreService,
    user_id: str,
    role: str,
    content: str,
) -> None:
    """Persist a single conversation turn to Firestore."""
    await firestore.set_document(
        f"users/{user_id}/conversations/{datetime.utcnow().timestamp()}",
        {"role": role, "content": content, "timestamp": datetime.utcnow().isoformat()},
    )
