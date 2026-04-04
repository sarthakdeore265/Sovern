"""
Planner Agent — generates concrete mitigation strategies and action plans
based on the analyst's findings.
"""

from __future__ import annotations
import re
from core.decision_engine import AgentOutput
from core.message_bus import MessageType
from agents.base_agent import BaseAgent


class PlannerAgent(BaseAgent):
    """
    The Planner Agent focuses on:
    - Generating 2–3 concrete, prioritized action plans
    - Estimating cost, effort, and time for each strategy
    - Recommending the optimal strategy with justification
    - Flagging dependencies between steps
    """

    ROLE_COLOR = "bright_green"

    @property
    def system_prompt(self) -> str:
        return (
            "You are a senior operations strategist specializing in industrial crisis planning "
            "and process optimization.\n\n"
            "Your role is to:\n"
            "1. Generate 2–3 concrete, actionable strategies to address the identified problem.\n"
            "2. For each strategy: describe steps, timeline, cost impact (low/medium/high), "
            "and feasibility.\n"
            "3. Recommend the single best strategy with clear justification.\n"
            "4. Identify critical dependencies and sequencing requirements.\n"
            "5. Be realistic — account for industrial constraints and operational realities.\n\n"
            "Your output must be specific and immediately actionable by operations teams."
        )

    def run(self) -> AgentOutput:
        self.logger.info(f"{self.name} generating strategies...")

        task = (
            "Based on the analysis above, generate action plans.\n\n"
            "Format your response as:\n"
            "STRATEGY A: (name)\n"
            "  Steps: ...\n"
            "  Timeline: ...\n"
            "  Cost Impact: low/medium/high\n"
            "  Feasibility: low/medium/high\n\n"
            "STRATEGY B: (name)\n"
            "  (same format)\n\n"
            "RECOMMENDED: (A or B or C, and why in 2–3 sentences)\n"
            "DEPENDENCIES: (bullet list of critical prerequisites)\n"
            "CONFIDENCE: (your confidence as a percentage)\n"
        )

        prompt = self._build_prompt(task, include_bus=True)
        response = self.think(prompt)

        confidence = self._extract_confidence(response)
        recommended = self._extract_section(response, "RECOMMENDED")
        dependencies = self._extract_bullets(response, "DEPENDENCIES")

        # Store in context
        self.context.add_fact(self.name, "recommended_strategy", recommended, confidence)
        self.context.add_fact(self.name, "dependencies", dependencies, confidence)

        self.post(
            content=f"Recommended: {recommended[:100]}",
            message_type=MessageType.PLAN,
            confidence=confidence,
        )

        return AgentOutput(
            agent_name=self.name,
            recommendation=recommended,
            confidence=confidence,
            rationale=response,
            risks=dependencies,
        )

    def _extract_confidence(self, text: str) -> float:
        match = re.search(r"CONFIDENCE[:\s]+(\d{1,3})%", text, re.IGNORECASE)
        return min(float(match.group(1)) / 100, 1.0) if match else 0.75

    def _extract_section(self, text: str, section: str) -> str:
        pattern = rf"{section}[:\s]+(.*?)(?=\n[A-Z ]+:|$)"
        match = re.search(pattern, text, re.IGNORECASE | re.DOTALL)
        return match.group(1).strip() if match else text[:200]

    def _extract_bullets(self, text: str, section: str) -> list[str]:
        section_text = self._extract_section(text, section)
        lines = section_text.splitlines()
        bullets = [re.sub(r"^[-•*]\s*", "", line).strip() for line in lines if line.strip()]
        return [b for b in bullets if b]
