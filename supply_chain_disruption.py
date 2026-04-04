"""
Scenario: Supply Chain Disruption

A critical supplier announces a 6-week delay on a key component.
The system must recommend a mitigation strategy.
"""

from llm.llm_router import LLMRouter
from agents.supervisor_agent import SupervisorAgent
from utils.logger import console, print_decision_report


PROBLEM = """
A tier-1 supplier (SupplyCo Ltd.) has announced an unexpected 6-week delivery delay 
on component XR-44, a critical sub-assembly used in 73% of our product lines.
Current warehouse inventory covers approximately 18 days of production at current rates.
The delay is attributed to a factory fire at their main facility in Chennai, India.
No confirmed alternative supplier is currently under contract.
Our Q3 production targets require 12,000 units of XR-44 over the next 8 weeks.
Penalties for missing OEM delivery commitments are $50,000 per day after day 30.
"""

DOMAIN = "supply_chain"


def run(provider: str = "claude") -> None:
    llm = LLMRouter(provider=provider)
    supervisor = SupervisorAgent(llm=llm, problem_statement=PROBLEM, domain=DOMAIN)
    report = supervisor.run()

    console.print("\n")
    print_decision_report(report.to_dict())

    # Optionally save report
    with open(f"traces/supply_chain_report_{provider}.md", "w") as f:
        f.write(report.to_markdown())
    console.print(f"\n[dim]Report saved to traces/supply_chain_report_{provider}.md[/dim]")


if __name__ == "__main__":
    import sys
    provider = sys.argv[1] if len(sys.argv) > 1 else "claude"
    run(provider)
