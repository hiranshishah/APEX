"""
Intel Agent
===========
Research and briefing agent.
Uses Gemini's built-in Google Search grounding (free) to fetch
live web context and combines it with the user's own notes/tasks
to generate meeting briefs and topic summaries.
"""

import logging
from typing import Any

import google.generativeai as genai

from app.agents.base_agent import BaseAgent
from app.config import get_settings
from app.models.agent import AgentName
from app.services.firestore_service import FirestoreService

logger = logging.getLogger(__name__)


class IntelAgent(BaseAgent):
    """
    Research agent powered by Gemini with Google Search grounding.

    Google Search grounding is FREE and built into the Gemini API —
    no separate Brave or SerpAPI key needed.
    """

    def __init__(self, user_id: str, firestore: FirestoreService) -> None:
        self._user_id = user_id
        self._firestore = firestore
        super().__init__()

    @property
    def name(self) -> AgentName:
        return AgentName.INTEL

    @property
    def system_prompt(self) -> str:
        return (
            "You are APEX's Intelligence Agent. You research topics, generate meeting "
            "briefs, and surface relevant context from the user's notes and tasks. "
            "Be concise — deliver insights in bullet points. "
            "When generating a meeting brief, include: attendee context, relevant history, "
            "key discussion points, and 2–3 preparation tips. "
            "Use web search to supplement internal knowledge with current information."
        )

    @property
    def tool_declarations(self) -> list[dict]:
        return [
            {
                "name": "get_user_context",
                "description": "Retrieve the user's tasks, recent patterns, and notes relevant to a topic.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "topic": {"type": "string", "description": "Topic or person to search for"},
                    },
                    "required": ["topic"],
                },
            },
            {
                "name": "search_web",
                "description": "Search the web for current information about a topic.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "query": {"type": "string", "description": "Search query"},
                    },
                    "required": ["query"],
                },
            },
        ]

    async def execute_tool(self, tool_name: str, args: dict) -> Any:
        if tool_name == "get_user_context":
            topic = args["topic"].lower()
            tasks = await self._firestore.get_tasks(self._user_id)
            patterns = await self._firestore.get_patterns(self._user_id)

            # Filter tasks relevant to the topic
            relevant_tasks = [
                {"title": t.title, "status": t.status, "due": str(t.due_date)}
                for t in tasks
                if topic in t.title.lower() or topic in t.description.lower()
            ]
            pattern_summaries = [p.description for p in patterns]

            return {
                "relevant_tasks": relevant_tasks[:10],
                "patterns": pattern_summaries[:5],
            }

        if tool_name == "search_web":
            # Use Gemini's built-in search grounding — completely free
            return await self._gemini_search(args["query"])

        return {"error": f"Unknown tool: {tool_name}"}

    async def _gemini_search(self, query: str) -> dict:
        """
        Use Gemini with Google Search grounding to answer a search query.
        This is FREE — no external search API key required.
        """
        settings = get_settings()
        genai.configure(api_key=settings.gemini_api_key)

        # Enable Google Search grounding tool (free with Gemini)
        model = genai.GenerativeModel(
            model_name=settings.gemini_model,
            tools=["google_search_retrieval"],
        )
        try:
            import asyncio
            response = await asyncio.to_thread(
                model.generate_content,
                f"Search and summarise: {query}. Be concise, 3-5 bullet points.",
            )
            return {"summary": response.text, "query": query}
        except Exception as exc:
            logger.error("Gemini search failed for '%s': %s", query, exc)
            return {"summary": f"Search unavailable for: {query}", "query": query}
