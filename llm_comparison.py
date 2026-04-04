"""
LLM Comparison — runs the same scenario across all configured providers
and produces a side-by-side comparison report.
"""

from __future__ import annotations
import json
from typing import List, Dict
from evaluation.benchmarks import Benchmarker, BenchmarkResult
from utils.logger import get_logger, console
from rich.table import Table
from rich.panel import Panel
from rich import box

logger = get_logger(__name__)

DEFAULT_PROVIDERS = ["openai", "claude", "gemini"]


class LLMComparison:
    """
    Runs a given industrial scenario across multiple LLM providers
    and compares their decision quality, confidence, and efficiency.
    """

    def __init__(self, providers: List[str] = None):
        self.providers = providers or DEFAULT_PROVIDERS
        self.benchmarker = Benchmarker()
        self._comparison_data: Dict[str, List[BenchmarkResult]] = {}

    def run(
        self,
        scenario_name: str,
        problem: str,
        domain: str,
        runs_per_provider: int = 1,
    ) -> None:
        console.print(
            Panel(
                f"[bold]Comparing {len(self.providers)} providers on:[/bold]\n{problem[:120]}...",
                title="🔬 LLM Comparison",
                border_style="bright_cyan",
            )
        )

        for provider in self.providers:
            logger.info(f"Running scenario with provider: {provider}")
            try:
                results = self.benchmarker.run_scenario(
                    scenario_name=scenario_name,
                    problem=problem,
                    domain=domain,
                    provider=provider,
                    runs=runs_per_provider,
                )
                self._comparison_data[provider] = results
            except Exception as e:
                logger.warning(f"Provider {provider} failed: {e}")
                self._comparison_data[provider] = []

        self._print_comparison()

    def _print_comparison(self) -> None:
        table = Table(
            title="🏆 Provider Comparison",
            box=box.ROUNDED,
            border_style="bright_magenta",
            show_lines=True,
        )
        table.add_column("Metric", style="bold white", no_wrap=True)
        for provider in self.providers:
            table.add_column(provider.upper(), style="cyan", justify="center")

        metrics = {
            "Avg Latency (s)": lambda r: f"{sum(x.latency_seconds for x in r) / len(r):.2f}",
            "Avg Confidence": lambda r: f"{sum(x.consensus_confidence for x in r) / len(r):.0%}",
            "Avg Tokens": lambda r: f"{int(sum(x.token_usage for x in r) / len(r))}",
            "Avg Risks Found": lambda r: f"{sum(x.risk_count for x in r) / len(r):.1f}",
            "Structural Score": lambda r: f"{sum(x.structural_score for x in r) / len(r):.0%}",
            "Avg Iterations": lambda r: f"{sum(x.iteration_count for x in r) / len(r):.1f}",
        }

        for metric_name, metric_fn in metrics.items():
            row = [metric_name]
            for provider in self.providers:
                results = self._comparison_data.get(provider, [])
                row.append(metric_fn(results) if results else "N/A")
            table.add_row(*row)

        console.print(table)

    def save_results(self, path: str = "traces/llm_comparison.json") -> None:
        import os
        os.makedirs("traces", exist_ok=True)
        data = {
            provider: [
                {
                    "scenario": r.scenario_name,
                    "latency": r.latency_seconds,
                    "tokens": r.token_usage,
                    "confidence": r.consensus_confidence,
                    "risks": r.risk_count,
                    "structural_score": r.structural_score,
                }
                for r in results
            ]
            for provider, results in self._comparison_data.items()
        }
        with open(path, "w") as f:
            json.dump(data, f, indent=2)
        console.print(f"[dim]Comparison results saved to {path}[/dim]")


if __name__ == "__main__":
    from scenarios.supply_chain_disruption import PROBLEM, DOMAIN

    comparison = LLMComparison(providers=["claude", "openai"])  # add "gemini" if key available
    comparison.run(
        scenario_name="supply_chain_disruption",
        problem=PROBLEM,
        domain=DOMAIN,
        runs_per_provider=1,
    )
    comparison.save_results()
