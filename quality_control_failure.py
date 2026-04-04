"""
Scenario: Quality Control Failure & Recall Risk

A batch of finished products has been flagged with a potential defect.
The system must assess recall risk and recommend a containment strategy.
"""

from llm.llm_router import LLMRouter
from agents.supervisor_agent import SupervisorAgent
from utils.logger import console, print_decision_report


PROBLEM = """
During routine final inspection, our QC team discovered that Batch #B2024-1147 
(2,800 units of industrial pressure regulators — Model PR-500) may have been 
manufactured with out-of-spec spring tension components (tolerance deviation: +8.4% 
vs. allowed ±3%).

Current status:
- 1,100 units have already shipped to 6 distributors across Europe and North America.
- 1,700 units remain in our warehouse, unshipped.
- The spring supplier (PartsCo GmbH) has confirmed the specification deviation in their 
  quality audit report issued this morning.
- PR-500 regulators are used in gas pipeline distribution systems. 
  A failure at operating pressure could cause a hazardous gas release.
- ISO 4126 and EU PED (Pressure Equipment Directive) compliance is mandatory.
- Potential regulatory fine for non-disclosure: up to €2M under EU PED Article 35.
- Cost of voluntary recall and replacement: estimated €380,000.
- Customer contracts include a no-fault liability clause covering consequential damages.
"""

DOMAIN = "quality_control"


def run(provider: str = "claude") -> None:
    llm = LLMRouter(provider=provider)
    supervisor = SupervisorAgent(llm=llm, problem_statement=PROBLEM, domain=DOMAIN)
    report = supervisor.run()

    console.print("\n")
    print_decision_report(report.to_dict())

    import os
    os.makedirs("traces", exist_ok=True)
    with open(f"traces/quality_control_report_{provider}.md", "w") as f:
        f.write(report.to_markdown())
    console.print(f"\n[dim]Report saved to traces/quality_control_report_{provider}.md[/dim]")


if __name__ == "__main__":
    import sys
    provider = sys.argv[1] if len(sys.argv) > 1 else "claude"
    run(provider)
