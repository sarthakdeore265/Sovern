"""
Analyst Agent — responsible for breaking down the problem, identifying key variables,
and surfacing data-driven insights from the problem statement.
"""

from __future__ import annotations
import re
from core.decision_engine import AgentOutput
from core.message_bus import MessageType
from agents.base_agent import BaseAgent


class AnalystAgent(BaseAgent):
    """
    The Analyst Agent focuses on:
    - Decomposing the industrial problem into key dimensions
    - Identifying measurable variables, constraints, and dependencies
    - Estimating risk levels and severity
    - Surfacing patterns or anomalies in the described scenario
    """

    ROLE_COLOR = "bright_blue"

    @property
    def system_prompt(self) -> str:
        return (
            "You are a senior industrial data analyst with 15 years of experience across "
            "manufacturing, supply chain, energy, and operations.\n\n"
            "Your role is to:\n"
            "1. Break down complex industrial problems into measurable components.\n"
            "2. Identify key variables, constraints, dependencies, and bottlenecks.\n"
            "3. Quantify risks where possible (low / medium / high / critical).\n"
            "4. Highlight patterns or red flags in the scenario.\n"
            "5. Output structured, concise findings — no fluff.\n\n"
            "Always be specific. Reference timelines, quantities, and percentages when available. "
            "Be critical and do not assume things will go smoothly."
        )

    def run(self) -> AgentOutput:
        self.logger.info(f"{self.name} starting analysis...")

        task = (
            "Analyze the industrial problem described above.\n\n"
            "Provide your output in the following format:\n"
            "SUMMARY: (1–2 sentence overview of the core problem)\n"
            "KEY VARIABLES: (bullet list of critical factors)\n"
            "RISKS: (bullet list of risks with severity: low/medium/high/critical)\n"
            "CONSTRAINTS: (bullet list of hard constraints)\n"
            "CONFIDENCE: (your confidence in this analysis as a percentage, e.g., 82%)\n"
        )

        prompt = self._build_prompt(task, include_bus=False)
        response = self.think(prompt)

        # Extract confidence
        confidence = self._extract_confidence(response)

        # Extract risks as a list
        risks = self._extract_bullets(response, "RISKS")

        # Store findings in shared context
        self.context.add_fact(self.name, "analysis_summary", self._extract_section(response, "SUMMARY"), confidence)
        self.context.add_fact(self.name, "key_variables", self._extract_bullets(response, "KEY VARIABLES"), confidence)
        self.context.add_fact(self.name, "constraints", self._extract_bullets(response, "CONSTRAINTS"), confidence)

        self.post(
            content=self._extract_section(response, "SUMMARY"),
            message_type=MessageType.ANALYSIS,
            confidence=confidence,
        )

        return AgentOutput(
            agent_name=self.name,
            recommendation=self._extract_section(response, "SUMMARY"),
            confidence=confidence,
            rationale=response,
            risks=risks,
        )

    # ── Parsing helpers ───────────────────────────────────────────────

    def _extract_confidence(self, text: str) -> float:
        match = re.search(r"CONFIDENCE[:\s]+(\d{1,3})%", text, re.IGNORECASE)
        if match:
            return min(float(match.group(1)) / 100, 1.0)
        return 0.75  # Default if not found

    def _extract_section(self, text: str, section: str) -> str:
        pattern = rf"{section}[:\s]+(.*?)(?=\n[A-Z ]+:|$)"
        match = re.search(pattern, text, re.IGNORECASE | re.DOTALL)
        return match.group(1).strip() if match else text[:200]

    def _extract_bullets(self, text: str, section: str) -> list[str]:
        section_text = self._extract_section(text, section)
        lines = section_text.splitlines()
        bullets = [re.sub(r"^[-•*]\s*", "", line).strip() for line in lines if line.strip()]
        return [b for b in bullets if b]
