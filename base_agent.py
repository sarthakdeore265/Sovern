"""
Base Agent — abstract interface that all specialized agents must implement.

Provides:
- Shared access to LLMRouter, MessageBus, and ContextManager
- A standard `run()` lifecycle method
- Built-in prompt construction helpers
"""

from __future__ import annotations
from abc import ABC, abstractmethod
from typing import Optional

from llm.llm_router import LLMRouter
from core.message_bus import MessageBus, Message, MessageType
from core.context_manager import ContextManager
from core.decision_engine import AgentOutput
from utils.logger import get_logger, print_agent_message


class BaseAgent(ABC):
    """
    Abstract base for all agents in the multi-agent system.

    Subclasses must implement:
        - `system_prompt` property → defines the agent's persona and constraints
        - `run()` method → executes the agent's reasoning and returns an AgentOutput
    """

    # Role color for terminal display (override in subclasses)
    ROLE_COLOR: str = "white"

    def __init__(
        self,
        name: str,
        llm: LLMRouter,
        bus: MessageBus,
        context: ContextManager,
    ):
        self.name = name
        self.llm = llm
        self.bus = bus
        self.context = context
        self.logger = get_logger(f"agent.{name.lower().replace(' ', '_')}")

    @property
    @abstractmethod
    def system_prompt(self) -> str:
        """Agent-specific system/role prompt."""
        ...

    @abstractmethod
    def run(self) -> AgentOutput:
        """
        Execute this agent's reasoning step.

        Returns:
            An AgentOutput with recommendation, confidence, rationale, risks, and flags.
        """
        ...

    # ── Helpers ──────────────────────────────────────────────────────

    def think(self, user_prompt: str) -> str:
        """Send a prompt to the LLM using this agent's system prompt."""
        return self.llm.complete(prompt=user_prompt, system_prompt=self.system_prompt)

    def post(
        self,
        content: str,
        message_type: MessageType,
        confidence: Optional[float] = None,
        recipient: Optional[str] = None,
    ) -> None:
        """Post a message to the shared message bus."""
        msg = Message(
            sender=self.name,
            content=content,
            message_type=message_type,
            confidence=confidence,
            recipient=recipient,
        )
        self.bus.post(msg)
        print_agent_message(self.name, content[:120], self.ROLE_COLOR)

    def read_context(self) -> str:
        """Get a formatted summary of shared context for use in prompts."""
        return self.context.to_summary_string()

    def read_bus(self) -> str:
        """Get formatted message history from the bus for use in prompts."""
        return self.bus.to_context_string()

    def _build_prompt(self, task: str, include_bus: bool = True) -> str:
        """Standard prompt builder that injects context and bus history."""
        parts = [self.read_context()]
        if include_bus and len(self.bus) > 0:
            parts.append("\n--- AGENT CONVERSATION SO FAR ---")
            parts.append(self.read_bus())
        parts.append(f"\n--- YOUR TASK ---\n{task}")
        return "\n".join(parts)
