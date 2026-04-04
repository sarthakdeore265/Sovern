"""
Supervisor Agent — orchestrates the full multi-agent pipeline.

Responsibilities:
- Spawns and sequences sub-agents
- Manages iteration cycles
- Synthesizes all outputs into a final decision
- Can trigger re-runs if confidence is below threshold
"""

from __future__ import annotations
from typing import List, Optional

from llm.llm_router import LLMRouter
from core.message_bus import MessageBus, Message, MessageType
from core.context_manager import ContextManager
from core.decision_engine import DecisionEngine, AgentOutput, DecisionReport
from agents.base_agent import BaseAgent
from agents.analyst_agent import AnalystAgent
from agents.planner_agent import PlannerAgent
from agents.validator_agent import ValidatorAgent
from utils.config import config
from utils.logger import get_logger, print_banner, console
from rich.rule import Rule


logger = get_logger(__name__)


class SupervisorAgent(BaseAgent):
    """
    The Supervisor orchestrates the full multi-agent decision pipeline:

    1. Analyst → identifies the problem structure
    2. Planner → proposes strategies
    3. Validator → critiques and endorses/disputes
    4. (optional repeat if confidence is low)
    5. Supervisor → synthesizes final recommendation
    """

    ROLE_COLOR = "bright_magenta"

    def __init__(
        self,
        llm: LLMRouter,
        problem_statement: str,
        domain: str = "general",
        max_iterations: Optional[int] = None,
    ):
        self.bus = MessageBus()
        self.context = ContextManager(problem_statement=problem_statement, domain=domain)

        super().__init__(
            name="Supervisor",
            llm=llm,
            bus=self.bus,
            context=self.context,
        )

        self.max_iterations = max_iterations or config.agent.max_iterations
        self.consensus_threshold = config.agent.consensus_threshold
        self.decision_engine = DecisionEngine(
            context=self.context,
            bus=self.bus,
            llm_provider=llm.provider,
        )

        # Instantiate sub-agents
        self._analyst = AnalystAgent("Analyst", llm, self.bus, self.context)
        self._planner = PlannerAgent("Planner", llm, self.bus, self.context)
        self._validator = ValidatorAgent("Validator", llm, self.bus, self.context)

    @property
    def system_prompt(self) -> str:
        return (
            "You are the lead industrial decision-making supervisor. "
            "Your job is to synthesize inputs from your analyst, planner, and validator agents "
            "into a single, definitive recommendation. You prioritize safety, feasibility, and "
            "operational impact. Deliver a clear, concise final decision."
        )

    def run(self) -> DecisionReport:
        """
        Run the full multi-agent pipeline and return a DecisionReport.
        """
        print_banner(
            "🤖 Multi-Agent Industrial Decision System",
            subtitle=f"Domain: {self.context.domain} | Provider: {self.llm.provider}",
        )
        console.print(f"\n[dim]Problem:[/dim] {self.context.problem_statement}\n")

        all_outputs: List[AgentOutput] = []
        iteration = 0

        while iteration < self.max_iterations:
            iteration += 1
            self.context.iteration = iteration
            console.print(Rule(f"[bold]Iteration {iteration}[/bold]", style="dim"))

            # ── Step 1: Analysis ──────────────────────────────────────
            console.print("\n[bold bright_blue]▶ Analyst[/bold bright_blue]")
            analyst_out = self._analyst.run()
            all_outputs.append(analyst_out)

            # ── Step 2: Planning ──────────────────────────────────────
            console.print("\n[bold bright_green]▶ Planner[/bold bright_green]")
            planner_out = self._planner.run()
            all_outputs.append(planner_out)

            # ── Step 3: Validation ────────────────────────────────────
            console.print("\n[bold bright_yellow]▶ Validator[/bold bright_yellow]")
            validator_out = self._validator.run()
            all_outputs.append(validator_out)

            # ── Check consensus ───────────────────────────────────────
            avg_confidence = sum(o.confidence for o in all_outputs) / len(all_outputs)
            verdict = self.context.get_fact("verdict") or "UNKNOWN"

            console.print(
                f"\n[dim]  Avg confidence: {avg_confidence:.0%} | "
                f"Threshold: {self.consensus_threshold:.0%} | "
                f"Verdict: {verdict}[/dim]"
            )

            if avg_confidence >= self.consensus_threshold and verdict != "DISPUTED":
                console.print("[green]  ✓ Consensus reached — proceeding to final synthesis.[/green]\n")
                break
            elif verdict == "DISPUTED" and iteration < self.max_iterations:
                console.print("[yellow]  ⚠ Plan disputed — initiating re-analysis...[/yellow]\n")
                self.context.advance_iteration()
            else:
                console.print("[yellow]  ⚠ Max iterations reached — proceeding with best available output.[/yellow]\n")
                break

        # ── Final supervisor synthesis ────────────────────────────────
        console.print("\n[bold bright_magenta]▶ Supervisor (Final Synthesis)[/bold bright_magenta]")
        final_out = self._synthesize(all_outputs)
        all_outputs.append(final_out)

        report = self.decision_engine.build_report(all_outputs)
        return report

    def _synthesize(self, outputs: List[AgentOutput]) -> AgentOutput:
        """Ask the supervisor LLM to produce the final unified recommendation."""
        task = (
            "You have received the following agent outputs:\n\n"
            + self.bus.to_context_string()
            + "\n\nNow produce the FINAL unified recommendation.\n"
            "Format:\n"
            "FINAL RECOMMENDATION: (1–3 clear action sentences)\n"
            "RATIONALE: (why this decision is optimal)\n"
            "OVERALL CONFIDENCE: (percentage)\n"
        )
        response = self.think(task)

        import re
        conf_match = re.search(r"OVERALL CONFIDENCE[:\s]+(\d{1,3})%", response, re.IGNORECASE)
        confidence = min(float(conf_match.group(1)) / 100, 1.0) if conf_match else 0.80

        rec_match = re.search(
            r"FINAL RECOMMENDATION[:\s]+(.*?)(?=\nRATIONALE:|$)", response, re.IGNORECASE | re.DOTALL
        )
        recommendation = rec_match.group(1).strip() if rec_match else response[:300]

        self.post(
            content=recommendation[:100],
            message_type=MessageType.DECISION,
            confidence=confidence,
        )

        return AgentOutput(
            agent_name=self.name,
            recommendation=recommendation,
            confidence=confidence,
            rationale=response,
        )
