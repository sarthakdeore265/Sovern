"""
Context Manager — shared working memory for the multi-agent system.

Stores the problem statement, intermediate findings, and accumulated
facts that all agents can read and contribute to.
"""

from __future__ import annotations
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional
from datetime import datetime


@dataclass
class Fact:
    """A single piece of knowledge contributed by an agent."""
    source_agent: str
    key: str
    value: Any
    confidence: float = 1.0
    timestamp: datetime = field(default_factory=datetime.utcnow)


class ContextManager:
    """
    Shared memory store accessible by all agents.

    Agents read the problem, write their findings as facts,
    and can review what others have contributed.
    """

    def __init__(self, problem_statement: str, domain: str = "general"):
        self.problem_statement = problem_statement
        self.domain = domain
        self.iteration: int = 0
        self._facts: Dict[str, Fact] = {}
        self._history: List[Dict] = []
        self.created_at = datetime.utcnow()

    # ── Fact management ──────────────────────────────────────────────

    def add_fact(self, source_agent: str, key: str, value: Any, confidence: float = 1.0) -> None:
        """Add or overwrite a fact in shared memory."""
        self._facts[key] = Fact(
            source_agent=source_agent,
            key=key,
            value=value,
            confidence=confidence,
        )

    def get_fact(self, key: str) -> Optional[Any]:
        """Retrieve a fact's value by key."""
        fact = self._facts.get(key)
        return fact.value if fact else None

    def get_all_facts(self) -> Dict[str, Any]:
        """Return all facts as a simple key-value dict."""
        return {k: f.value for k, f in self._facts.items()}

    def get_facts_by_agent(self, agent_name: str) -> Dict[str, Any]:
        return {k: f.value for k, f in self._facts.items() if f.source_agent == agent_name}

    # ── History ──────────────────────────────────────────────────────

    def snapshot(self, label: str = "") -> None:
        """Save a snapshot of the current state for auditing."""
        self._history.append({
            "iteration": self.iteration,
            "label": label,
            "facts": dict(self._facts),
            "timestamp": datetime.utcnow().isoformat(),
        })

    def get_history(self) -> List[Dict]:
        return list(self._history)

    # ── Serialization ────────────────────────────────────────────────

    def to_summary_string(self) -> str:
        """Format shared context for injection into agent prompts."""
        lines = [
            f"PROBLEM: {self.problem_statement}",
            f"DOMAIN: {self.domain}",
            f"ITERATION: {self.iteration}",
            "",
            "KNOWN FACTS:",
        ]
        for key, fact in self._facts.items():
            conf = f" (confidence: {fact.confidence:.0%})" if fact.confidence < 1.0 else ""
            lines.append(f"  [{fact.source_agent}] {key}: {fact.value}{conf}")
        return "\n".join(lines)

    def advance_iteration(self) -> None:
        self.iteration += 1
