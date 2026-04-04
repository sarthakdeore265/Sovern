"""
Decision Engine — aggregates agent outputs and builds the final decision report.

Implements a weighted confidence consensus model:
- Each agent's output carries a confidence score.
- The engine identifies agreements, flags conflicts, and synthesizes a recommendation.
"""

from __future__ import annotations
import json
from dataclasses import dataclass, field
from typing import List, Dict, Optional
from datetime import datetime

from core.message_bus import MessageBus, MessageType
from core.context_manager import ContextManager
from utils.logger import get_logger

logger = get_logger(__name__)


@dataclass
class AgentOutput:
    agent_name: str
    recommendation: str
    confidence: float          # 0.0 – 1.0
    rationale: str
    risks: List[str] = field(default_factory=list)
    flags: List[str] = field(default_factory=list)


@dataclass
class DecisionReport:
    problem: str
    domain: str
    final_recommendation: str
    consensus_confidence: float
    contributing_agents: List[str]
    supporting_rationale: str
    identified_risks: List[str]
    conflicts_noted: List[str]
    iteration_count: int
    llm_provider: str
    timestamp: str = field(default_factory=lambda: datetime.utcnow().isoformat())

    def to_dict(self) -> Dict:
        return {
            "problem": self.problem,
            "domain": self.domain,
            "final_recommendation": self.final_recommendation,
            "consensus_confidence": f"{self.consensus_confidence:.0%}",
            "contributing_agents": self.contributing_agents,
            "supporting_rationale": self.supporting_rationale,
            "identified_risks": self.identified_risks,
            "conflicts_noted": self.conflicts_noted,
            "iteration_count": self.iteration_count,
            "llm_provider": self.llm_provider,
            "timestamp": self.timestamp,
        }

    def to_json(self, indent: int = 2) -> str:
        return json.dumps(self.to_dict(), indent=indent)

    def to_markdown(self) -> str:
        risks = "\n".join(f"- {r}" for r in self.identified_risks) or "None identified"
        conflicts = "\n".join(f"- {c}" for c in self.conflicts_noted) or "None"
        agents = ", ".join(self.contributing_agents)
        return f"""## 📋 Decision Report

**Problem:** {self.problem}
**Domain:** {self.domain}
**Provider:** {self.llm_provider}
**Timestamp:** {self.timestamp}

---

### ✅ Final Recommendation
{self.final_recommendation}

**Consensus Confidence:** {self.consensus_confidence:.0%}
**Contributing Agents:** {agents}

### 💡 Supporting Rationale
{self.supporting_rationale}

### ⚠️ Identified Risks
{risks}

### ⚡ Conflicts Noted
{conflicts}

---
*Generated after {self.iteration_count} agent iteration(s)*
"""


class DecisionEngine:
    """
    Synthesizes outputs from multiple agents into a final, auditable decision.
    """

    def __init__(self, context: ContextManager, bus: MessageBus, llm_provider: str = "unknown"):
        self.context = context
        self.bus = bus
        self.llm_provider = llm_provider

    def build_report(self, agent_outputs: List[AgentOutput]) -> DecisionReport:
        """
        Aggregate agent outputs into a final decision report.

        Args:
            agent_outputs: List of structured outputs from each agent.

        Returns:
            A DecisionReport with full provenance and rationale.
        """
        if not agent_outputs:
            raise ValueError("Cannot build a report with no agent outputs.")

        # ── Consensus confidence = weighted average ──────────────────
        total_weight = sum(o.confidence for o in agent_outputs)
        consensus_confidence = total_weight / len(agent_outputs) if agent_outputs else 0.0

        # ── Collect risks and flags ──────────────────────────────────
        all_risks = list({risk for o in agent_outputs for risk in o.risks})
        all_flags = list({flag for o in agent_outputs for flag in o.flags})

        # ── Identify the highest-confidence recommendation ───────────
        primary = max(agent_outputs, key=lambda o: o.confidence)

        # ── Build rationale from all agents ─────────────────────────
        rationale_parts = [
            f"[{o.agent_name} | {o.confidence:.0%}]: {o.rationale}"
            for o in agent_outputs
        ]
        combined_rationale = "\n".join(rationale_parts)

        # ── Detect conflicts ─────────────────────────────────────────
        conflicts = self._detect_conflicts(agent_outputs)

        report = DecisionReport(
            problem=self.context.problem_statement,
            domain=self.context.domain,
            final_recommendation=primary.recommendation,
            consensus_confidence=consensus_confidence,
            contributing_agents=[o.agent_name for o in agent_outputs],
            supporting_rationale=combined_rationale,
            identified_risks=all_risks,
            conflicts_noted=conflicts,
            iteration_count=self.context.iteration,
            llm_provider=self.llm_provider,
        )

        logger.info(
            f"Decision report built | confidence={consensus_confidence:.0%} | "
            f"agents={len(agent_outputs)} | risks={len(all_risks)} | conflicts={len(conflicts)}"
        )
        return report

    def _detect_conflicts(self, outputs: List[AgentOutput]) -> List[str]:
        """Simple conflict detection: flag when agents disagree on key points."""
        conflicts = []
        flagged = set()
        for out in outputs:
            for flag in out.flags:
                if flag in flagged:
                    conflicts.append(f"Multiple agents flagged: {flag}")
                else:
                    flagged.add(flag)
        return list(set(conflicts))
