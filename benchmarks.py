"""
Benchmarks — evaluates the quality of agent decisions.

Metrics:
- Confidence calibration
- Response consistency (same problem, multiple runs)
- Structural completeness (does the report have all required fields?)
- Latency per agent
- Token efficiency
"""

from __future__ import annotations
import time
import statistics
from dataclasses import dataclass, field
from typing import List, Dict, Any

from core.decision_engine import DecisionReport
from utils.logger import get_logger, console
from rich.table import Table
from rich import box

logger = get_logger(__name__)

REQUIRED_REPORT_FIELDS = [
    "final_recommendation",
    "consensus_confidence",
    "contributing_agents",
    "supporting_rationale",
    "identified_risks",
    "timestamp",
]


@dataclass
class BenchmarkResult:
    scenario_name: str
    provider: str
    latency_seconds: float
    token_usage: int
    consensus_confidence: float
    risk_count: int
    structural_score: float      # 0.0 – 1.0 (completeness)
    conflict_count: int
    iteration_count: int
    verdict: str = "UNKNOWN"
    metadata: Dict[str, Any] = field(default_factory=dict)


class Benchmarker:
    """
    Runs a scenario multiple times and collects performance metrics.
    """

    def __init__(self):
        self._results: List[BenchmarkResult] = []

    def run_scenario(
        self,
        scenario_name: str,
        problem: str,
        domain: str,
        provider: str,
        runs: int = 1,
    ) -> List[BenchmarkResult]:
        from llm.llm_router import LLMRouter
        from agents.supervisor_agent import SupervisorAgent

        results = []
        for run_idx in range(runs):
            logger.info(f"Benchmark run {run_idx + 1}/{runs} | {scenario_name} | {provider}")
            llm = LLMRouter(provider=provider)
            supervisor = SupervisorAgent(llm=llm, problem_statement=problem, domain=domain)

            start = time.time()
            report = supervisor.run()
            elapsed = time.time() - start

            result = BenchmarkResult(
                scenario_name=scenario_name,
                provider=provider,
                latency_seconds=round(elapsed, 2),
                token_usage=llm.get_token_usage(),
                consensus_confidence=report.consensus_confidence,
                risk_count=len(report.identified_risks),
                structural_score=self._structural_score(report),
                conflict_count=len(report.conflicts_noted),
                iteration_count=report.iteration_count,
                verdict=report.identified_risks[0] if report.identified_risks else "N/A",
            )
            results.append(result)
            self._results.append(result)

        return results

    def _structural_score(self, report: DecisionReport) -> float:
        report_dict = report.to_dict()
        present = sum(
            1 for f in REQUIRED_REPORT_FIELDS
            if report_dict.get(f) not in (None, "", [], {})
        )
        return round(present / len(REQUIRED_REPORT_FIELDS), 2)

    def summary_table(self) -> None:
        """Print a Rich summary table of all benchmark results."""
        if not self._results:
            console.print("[yellow]No benchmark results to display.[/yellow]")
            return

        table = Table(
            title="📊 Benchmark Results",
            box=box.ROUNDED,
            border_style="bright_cyan",
            show_lines=True,
        )
        table.add_column("Scenario", style="bold white")
        table.add_column("Provider", style="cyan")
        table.add_column("Latency (s)", style="yellow")
        table.add_column("Tokens", style="magenta")
        table.add_column("Confidence", style="green")
        table.add_column("Risks", style="red")
        table.add_column("Structural", style="blue")
        table.add_column("Iterations", style="dim")

        for r in self._results:
            table.add_row(
                r.scenario_name,
                r.provider,
                str(r.latency_seconds),
                str(r.token_usage),
                f"{r.consensus_confidence:.0%}",
                str(r.risk_count),
                f"{r.structural_score:.0%}",
                str(r.iteration_count),
            )

        console.print(table)

    def aggregate_stats(self) -> Dict[str, Any]:
        """Return aggregate stats across all runs."""
        if not self._results:
            return {}
        return {
            "total_runs": len(self._results),
            "avg_latency": round(statistics.mean(r.latency_seconds for r in self._results), 2),
            "avg_confidence": round(statistics.mean(r.consensus_confidence for r in self._results), 3),
            "avg_tokens": round(statistics.mean(r.token_usage for r in self._results)),
            "avg_structural_score": round(statistics.mean(r.structural_score for r in self._results), 2),
        }
