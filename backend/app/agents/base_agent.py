"""
Base Agent
==========
Abstract foundation for all APEX agents.

Every agent:
  - Has a name, system prompt, and a set of Gemini function declarations
  - Runs a self-contained agentic loop (call Gemini -> execute tools -> repeat)
  - Streams AgentEvents back to the caller via an async generator
"""

import asyncio
import json
import logging
from abc import ABC, abstractmethod
from typing import AsyncGenerator, Any

import google.generativeai as genai
from google.generativeai import protos

from app.config import get_settings
from app.models.agent import AgentEvent, AgentEventType, AgentName

logger = logging.getLogger(__name__)


class BaseAgent(ABC):
    """
    Abstract base class for all APEX agents.

    Subclasses must implement:
      - name        -> AgentName enum value
      - system_prompt  -> string describing the agent's role
      - tool_declarations -> list of Gemini function declaration dicts
      - execute_tool(name, args) -> coroutine that calls the real tool
    """

    def __init__(self) -> None:
        settings = get_settings()
        genai.configure(api_key=settings.gemini_api_key)
        self._model = genai.GenerativeModel(
            model_name=settings.gemini_model,
            system_instruction=self.system_prompt,
            tools=(
                [{"function_declarations": self.tool_declarations}]
                if self.tool_declarations
                else []
            ),
        )

    # -- Subclass Contract --

    @property
    @abstractmethod
    def name(self) -> AgentName:
        """The unique identifier for this agent."""
        ...

    @property
    @abstractmethod
    def system_prompt(self) -> str:
        """The system instruction Gemini receives at the start of every chat."""
        ...

    @property
    def tool_declarations(self) -> list[dict]:
        """
        List of Gemini function declaration dicts.
        Override in subclasses that use tools.
        Default: no tools (pure reasoning agent).
        """
        return []

    @abstractmethod
    async def execute_tool(self, tool_name: str, args: dict) -> Any:
        """Execute a tool call and return the result."""
        ...

    # -- Agentic Loop --

    async def run(
        self,
        user_message: str,
        context: str = "",
    ) -> AsyncGenerator[AgentEvent, None]:
        """
        Run the agent on user_message, streaming AgentEvents.

        The loop:
          1. Send message to Gemini (with optional context)
          2. If Gemini calls a tool -> execute it, send result back
          3. Repeat until Gemini produces a final text response
          4. Yield the final AgentEvent(RESPONSE)
        """
        full_prompt = f"{context}\n\n{user_message}".strip() if context else user_message

        yield AgentEvent(
            event_type=AgentEventType.THINKING,
            agent=self.name,
            message=f"{self.name.value} is thinking...",
        )

        chat = self._model.start_chat()

        # Run the tool-use loop in a thread (Gemini SDK is sync)
        response = await asyncio.to_thread(chat.send_message, full_prompt)

        # Agentic loop -- keep going while Gemini requests tool calls
        while True:
            function_calls = [
                part.function_call
                for part in response.parts
                if part.function_call
            ]

            if not function_calls:
                # No more tool calls -- extract final text and we're done
                final_text = "".join(
                    part.text for part in response.parts if hasattr(part, "text")
                )
                yield AgentEvent(
                    event_type=AgentEventType.RESPONSE,
                    agent=self.name,
                    message=final_text,
                )
                return

            # Execute each tool call and collect responses
            tool_response_parts: list[protos.Part] = []

            for fc in function_calls:
                tool_name = fc.name
                tool_args = dict(fc.args)

                # Notify frontend the tool is being called
                yield AgentEvent(
                    event_type=AgentEventType.TOOL_CALL,
                    agent=self.name,
                    message=f"Calling {tool_name}",
                    tool_name=tool_name,
                    tool_args=tool_args,
                )

                try:
                    result = await self.execute_tool(tool_name, tool_args)
                    # Serialize to plain JSON to avoid proto MapComposite issues
                    result = json.loads(json.dumps(result, default=str))
                except Exception as exc:
                    logger.error("Tool %s failed: %s", tool_name, exc, exc_info=True)
                    result = {"error": str(exc)}

                yield AgentEvent(
                    event_type=AgentEventType.TOOL_RESULT,
                    agent=self.name,
                    message=f"{tool_name} returned",
                    tool_name=tool_name,
                )

                tool_response_parts.append(
                    protos.Part(
                        function_response=protos.FunctionResponse(
                            name=tool_name,
                            response={"result": result},
                        )
                    )
                )

            # Send all tool results back to Gemini
            response = await asyncio.to_thread(
                chat.send_message, tool_response_parts
            )
