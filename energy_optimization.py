"""
Scenario: Energy Demand & Cost Optimization

A manufacturing plant faces a sudden spike in energy costs and grid instability.
The system must recommend an energy allocation and cost-reduction strategy.
"""

from llm.llm_router import LLMRouter
from agents.supervisor_agent import SupervisorAgent
from utils.logger import console, print_decision_report


PROBLEM = """
Our primary manufacturing facility (180,000 sq ft) is experiencing a critical energy situation:
- Electricity tariffs have increased 38% effective immediately due to new peak-pricing regulations.
- The local grid operator has issued a Demand Response notice requiring a 15% load reduction
  during peak hours (2 PM – 8 PM) for the next 30 days or face $25,000/day penalty.
- Our on-site solar array (400 kW capacity) is operating at 60% efficiency due to panel degradation.
- Current peak demand: 2.4 MW. Baseline non-peak demand: 1.1 MW.
- We have a 500 kW diesel backup generator (fuel cost: $0.28/kWh vs grid $0.19/kWh off-peak).
- Three production lines account for 65% of peak energy usage (Lines A, C, and F).
- Line A produces time-sensitive pharmaceutical packaging; shutdown is not an option.
- Lines C and F produce standard industrial fittings with 3-week delivery windows.
- Battery energy storage system (BESS) capacity: 800 kWh — currently at 45% charge.
"""

DOMAIN = "energy_management"


def run(provider: str = "claude") -> None:
    llm = LLMRouter(provider=provider)
    supervisor = SupervisorAgent(llm=llm, problem_statement=PROBLEM, domain=DOMAIN)
    report = supervisor.run()

    console.print("\n")
    print_decision_report(report.to_dict())

    import os
    os.makedirs("traces", exist_ok=True)
    with open(f"traces/energy_optimization_report_{provider}.md", "w") as f:
        f.write(report.to_markdown())
    console.print(f"\n[dim]Report saved to traces/energy_optimization_report_{provider}.md[/dim]")


if __name__ == "__main__":
    import sys
    provider = sys.argv[1] if len(sys.argv) > 1 else "claude"
    run(provider)
