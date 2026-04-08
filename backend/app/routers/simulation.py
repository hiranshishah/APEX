"""
Simulation Router
=================
Endpoints to trigger SimWeek and retrieve blueprints.
"""

import logging
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from app.agents.sim_orchestrator import SimOrchestrator
from app.models.agent import AgentEventType
from app.models.blueprint import WeekBlueprint
from app.services.firestore_service import FirestoreService
from app.utils.security import get_current_user, get_firestore

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/simulation", tags=["simulation"])


class SimulationRequest(BaseModel):
    week_start: str | None = None       # ISO date string; defaults to next Monday
    user_lat: float = 0.0
    user_lon: float = 0.0


class ApproveFixRequest(BaseModel):
    blueprint_id: str
    fix_id: str
    approved: bool


# ── Run Simulation ──────────────────────────────────────────────

@router.post("/run")
async def run_simulation(
    request: SimulationRequest,
    user: dict = Depends(get_current_user),
    firestore: FirestoreService = Depends(get_firestore),
):
    """
    Trigger a SimWeek simulation.
    Streams JSON-lines of AgentEvents back to the client.
    """
    user_id = user["sub"]
    token_data = await firestore.get_google_tokens(user_id)
    if not token_data:
        raise HTTPException(status_code=400, detail="Google account not connected")

    week_start = (
        datetime.fromisoformat(request.week_start)
        if request.week_start
        else None
    )

    sim = SimOrchestrator(
        user_id=user_id,
        token_data=token_data,
        firestore=firestore,
        user_home_address="",
    )

    async def event_stream():
        async for event in sim.run_simulation(
            week_start=week_start,
            user_lat=request.user_lat,
            user_lon=request.user_lon,
        ):
            yield event.model_dump_json() + "\n"

    return StreamingResponse(event_stream(), media_type="application/x-ndjson")


# ── Blueprints ──────────────────────────────────────────────────

@router.get("/blueprints")
async def get_blueprints(
    user: dict = Depends(get_current_user),
    firestore: FirestoreService = Depends(get_firestore),
) -> list[WeekBlueprint]:
    """Return the user's recent week blueprints."""
    return await firestore.get_blueprints(user["sub"])


@router.get("/blueprints/active")
async def get_active_blueprint(
    user: dict = Depends(get_current_user),
    firestore: FirestoreService = Depends(get_firestore),
) -> WeekBlueprint | dict:
    """Return the currently active blueprint, or a message if none exists."""
    blueprint = await firestore.get_active_blueprint(user["sub"])
    if not blueprint:
        return {"message": "No active blueprint. Run a simulation first."}
    return blueprint


# ── Fix Approval ────────────────────────────────────────────────

@router.post("/fixes/approve")
async def approve_fix(
    request: ApproveFixRequest,
    user: dict = Depends(get_current_user),
    firestore: FirestoreService = Depends(get_firestore),
) -> dict:
    """
    Approve or reject a proposed fix from the Resolution Agent.
    Approved fixes are applied to the calendar via SchedAgent.
    """
    blueprints = await firestore.get_blueprints(user["sub"])
    blueprint = next((b for b in blueprints if b.blueprint_id == request.blueprint_id), None)

    if not blueprint:
        raise HTTPException(status_code=404, detail="Blueprint not found")

    for fix in blueprint.proposed_fixes:
        if fix.fix_id == request.fix_id:
            fix.approved = request.approved
            if request.approved:
                fix.applied_at = datetime.utcnow()

    await firestore.save_blueprint(blueprint)
    action = "approved" if request.approved else "rejected"
    return {"status": action, "fix_id": request.fix_id}
