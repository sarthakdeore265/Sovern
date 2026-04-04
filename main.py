"""
main.py — Command-line entry point for the Multi-Agent Industrial Decision System.

Usage:
    python main.py --scenario supply_chain --provider claude
    python main.py --scenario equipment_failure --provider openai
    python main.py --scenario energy --provider gemini
    python main.py --scenario quality --provider claude
    python main.py --compare --scenario supply_chain
    python main.py --custom "Your problem description here" --domain general
"""

import argparse
import os
import sys

from rich.console import Console
from utils.logger import print_banner, print_decision_report

console = Console()

SCENARIOS = {
    "supply_chain": ("scenarios.supply_chain_disruption", "Supply Chain Disruption"),
    "equipment":    ("scenarios.equipment_failure",       "Equipment Failure"),
    "energy":       ("scenarios.energy_optimization",     "Energy Optimization"),
    "quality":      ("scenarios.quality_control_failure", "Quality Control Failure"),
}


def run_scenario(scenario_key: str, provider: str) -> None:
    if scenario_key not in SCENARIOS:
        console.print(f"[red]Unknown scenario: '{scenario_key}'. Choose from: {list(SCENARIOS.keys())}[/red]")
        sys.exit(1)

    module_path, label = SCENARIOS[scenario_key]
    console.print(f"\n[bold cyan]Running scenario:[/bold cyan] {label} | [bold cyan]Provider:[/bold cyan] {provider}\n")

    import importlib
    module = importlib.import_module(module_path)
    module.run(provider=provider)


def run_custom(problem: str, domain: str, provider: str) -> None:
    from llm.llm_router import LLMRouter
    from agents.supervisor_agent import SupervisorAgent

    console.print(f"\n[bold cyan]Running custom scenario[/bold cyan] | Provider: {provider}\n")
    llm = LLMRouter(provider=provider)
    supervisor = SupervisorAgent(llm=llm, problem_statement=problem, domain=domain)
    report = supervisor.run()

    console.print("\n")
    print_decision_report(report.to_dict())

    os.makedirs("traces", exist_ok=True)
    path = f"traces/custom_report_{provider}.md"
    with open(path, "w") as f:
        f.write(report.to_markdown())
    console.print(f"\n[dim]Report saved to {path}[/dim]")


def run_comparison(scenario_key: str) -> None:
    if scenario_key not in SCENARIOS:
        console.print(f"[red]Unknown scenario: '{scenario_key}'[/red]")
        sys.exit(1)

    module_path, _ = SCENARIOS[scenario_key]
    import importlib
    module = importlib.import_module(module_path)

    from evaluation.llm_comparison import LLMComparison
    comparison = LLMComparison(providers=["claude", "openai"])
    comparison.run(
        scenario_name=scenario_key,
        problem=module.PROBLEM,
        domain=module.DOMAIN,
        runs_per_provider=1,
    )
    comparison.save_results()


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Multi-Agent AI System for Industrial Decision Making",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python main.py --scenario supply_chain --provider claude
  python main.py --scenario equipment --provider openai
  python main.py --compare --scenario energy
  python main.py --custom "Machine #5 is overheating" --domain manufacturing --provider claude
        """,
    )

    parser.add_argument(
        "--scenario", "-s",
        choices=list(SCENARIOS.keys()),
        help="Built-in scenario to run",
    )
    parser.add_argument(
        "--provider", "-p",
        choices=["claude", "openai", "gemini"],
        default="claude",
        help="LLM provider to use (default: claude)",
    )
    parser.add_argument(
        "--compare", "-c",
        action="store_true",
        help="Run cross-provider comparison for the selected scenario",
    )
    parser.add_argument(
        "--custom",
        type=str,
        metavar="PROBLEM",
        help="Custom problem statement to analyze",
    )
    parser.add_argument(
        "--domain",
        type=str,
        default="general",
        help="Domain for custom problem (default: general)",
    )
    parser.add_argument(
        "--list", "-l",
        action="store_true",
        help="List all available scenarios",
    )

    args = parser.parse_args()

    print_banner(
        "🤖 Multi-Agent Industrial Decision System",
        subtitle="Powered by GPT-4 · Claude · Gemini",
    )

    if args.list:
        console.print("\n[bold]Available Scenarios:[/bold]")
        for key, (_, label) in SCENARIOS.items():
            console.print(f"  [cyan]{key:20}[/cyan] {label}")
        return

    if args.compare:
        scenario = args.scenario or "supply_chain"
        run_comparison(scenario)
    elif args.custom:
        run_custom(problem=args.custom, domain=args.domain, provider=args.provider)
    elif args.scenario:
        run_scenario(scenario_key=args.scenario, provider=args.provider)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
