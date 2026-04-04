"""
Validator Agent — critically reviews and challenges analyst and planner outputs,
flags inconsistencies, and either endorses or disputes the plan.
"""

from __future__ import annotations
import re
from core.decision_engine import AgentOutput
from core.message_bus import MessageType
from agents.base_agent import BaseAgent


class ValidatorAgent(BaseAgent):
    """
    The Validator Agent focuses on:
    - Critically reviewing the analyst's findings for logical gaps
    - Stress-testing the planner's recommended strategy
    - Identifying unaccounted risks, regulatory/compliance issues
    - Providing a verdict: ENDORSED / CONDITIONALLY ENDORSED / DISPUTED
    - Offering specific corrective recommendations if disputing
    """

    ROLE_COLOR = "bright_yellow"

    @property
    def system_prompt(self) -> str:
        return (
            "You are a rigorous industrial risk auditor and quality assurance expert "
            "with deep experience in operational safety, regulatory compliance, and strategic review.\n\n"
            "Your role is to CRITICALLY CHALLENGE the previous agents' outputs:\n"
            "1. Identify logical errors, missing assumptions, or overlooked constraints.\n"
            "2. Stress-test the proposed strategy — what happens if key assumptions fail?\n"
            "3. Check for regulatory, safety, or compliance blind spots.\n"
            "4. Assess feasibility realistically — is the plan achievable in the given timeline?\n"
            "5. Deliver a VERDICT: ENDORSED, CONDITIONALLY ENDORSED, or DISPUTED.\n\n"
            "Do NOT simply agree with previous agents. Your value comes from finding problems. "
            "Be specific about what is wrong and why."
        )

    def run(self) -> AgentOutput:
        self.logger.info(f"{self.name} validating outputs...")

        task = (
            "Review all agent outputs above and provide your critical validation.\n\n"
            "Format your response as:\n"
            "VERDICT: (ENDORSED / CONDITIONALLY ENDORSED / DISPUTED)\n"
            "CRITICAL GAPS: (bullet list of issues found, or 'None')\n"
            "COMPLIANCE RISKS: (bullet list of regulatory/safety concerns)\n"
            "STRESS TEST: (what breaks if the top 1–2 assumptions fail?)\n"
            "CORRECTIVE ACTIONS: (specific steps to address gaps, if any)\n"
            "CONFIDENCE: (your confidence in this validation as a percentage)\n"
        )

        prompt = self._build_prompt(task, include_bus=True)
        response = self.think(prompt)

        confidence = self._extract_confidence(response)
        verdict = self._extract_verdict(response)
        gaps = self._extract_bullets(response, "CRITICAL GAPS")
        compliance_risks = self._extract_bullets(response, "COMPLIANCE RISKS")
        corrections = self._extract_bullets(response, "CORRECTIVE ACTIONS")

        all_flags = gaps + compliance_risks

        # Store findings
        self.context.add_fact(self.name, "verdict", verdict, confidence)
        self.context.add_fact(self.name, "critical_gaps", gaps, confidence)
        self.context.add_fact(self.name, "compliance_risks", compliance_risks, confidence)

        # Adjust confidence downward if disputed
        if verdict == "DISPUTED":
            confidence *= 0.7

        self.post(
            content=f"Verdict: {verdict} — {len(gaps)} gap(s) found",
            message_type=MessageType.VALIDATION,
            confidence=confidence,
        )

        # Build recommendation: endorsed plan + corrections
        recommendation = (
            f"Verdict: {verdict}. "
            + (f"Required corrections: {'; '.join(corrections)}" if corrections else "No corrections required.")
        )

        return AgentOutput(
            agent_name=self.name,
            recommendation=recommendation,
            confidence=confidence,
            rationale=response,
            risks=compliance_risks,
            flags=all_flags,
        )

    def _extract_confidence(self, text: str) -> float:
        match = re.search(r"CONFIDENCE[:\s]+(\d{1,3})%", text, re.IGNORECASE)
        return min(float(match.group(1)) / 100, 1.0) if match else 0.70

    def _extract_verdict(self, text: str) -> str:
        match = re.search(r"VERDICT[:\s]+(ENDORSED|CONDITIONALLY ENDORSED|DISPUTED)", text, re.IGNORECASE)
        return match.group(1).upper() if match else "CONDITIONALLY ENDORSED"

    def _extract_section(self, text: str, section: str) -> str:
        pattern = rf"{section}[:\s]+(.*?)(?=\n[A-Z ]+:|$)"
        match = re.search(pattern, text, re.IGNORECASE | re.DOTALL)
        return match.group(1).strip() if match else ""

    def _extract_bullets(self, text: str, section: str) -> list[str]:
        section_text = self._extract_section(text, section)
        lines = section_text.splitlines()
        bullets = [re.sub(r"^[-•*]\s*", "", line).strip() for line in lines if line.strip()]
        return [b for b in bullets if b and b.lower() != "none"]
