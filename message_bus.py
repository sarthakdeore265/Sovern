"""
Message Bus — the communication backbone of the multi-agent system.

Agents post messages to the bus and can read messages from other agents.
Provides a shared, ordered audit trail of all inter-agent communication.
"""

from __future__ import annotations
import uuid
from dataclasses import dataclass, field
from datetime import datetime
from typing import List, Optional
from enum import Enum


class MessageType(str, Enum):
    ANALYSIS = "ANALYSIS"
    PLAN = "PLAN"
    VALIDATION = "VALIDATION"
    FEEDBACK = "FEEDBACK"
    DECISION = "DECISION"
    ERROR = "ERROR"
    INFO = "INFO"


@dataclass
class Message:
    sender: str
    content: str
    message_type: MessageType
    recipient: Optional[str] = None       # None = broadcast to all
    confidence: Optional[float] = None    # 0.0 – 1.0
    metadata: dict = field(default_factory=dict)
    timestamp: datetime = field(default_factory=datetime.utcnow)
    id: str = field(default_factory=lambda: str(uuid.uuid4())[:8])

    def __str__(self) -> str:
        conf_str = f" [conf={self.confidence:.0%}]" if self.confidence is not None else ""
        return (
            f"[{self.timestamp.strftime('%H:%M:%S')}] "
            f"[{self.message_type.value}] "
            f"{self.sender}{conf_str}: {self.content[:120]}"
        )


class MessageBus:
    """
    In-memory message bus for agent communication.

    Agents post messages; the supervisor and other agents can read
    all messages or filter by sender/type.
    """

    def __init__(self):
        self._messages: List[Message] = []

    def post(self, message: Message) -> None:
        """Add a message to the bus."""
        self._messages.append(message)

    def get_all(self) -> List[Message]:
        """Return all messages in chronological order."""
        return list(self._messages)

    def get_by_sender(self, sender: str) -> List[Message]:
        return [m for m in self._messages if m.sender == sender]

    def get_by_type(self, message_type: MessageType) -> List[Message]:
        return [m for m in self._messages if m.message_type == message_type]

    def get_latest(self, n: int = 5) -> List[Message]:
        return self._messages[-n:]

    def get_thread(self, agent_names: List[str]) -> List[Message]:
        """Return messages from a specific set of agents."""
        return [m for m in self._messages if m.sender in agent_names]

    def to_context_string(self) -> str:
        """Serialize all messages into a readable string for LLM context."""
        if not self._messages:
            return "(No messages yet)"
        return "\n".join(str(m) for m in self._messages)

    def clear(self) -> None:
        self._messages.clear()

    def __len__(self) -> int:
        return len(self._messages)
