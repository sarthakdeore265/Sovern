"""
Scenario: Equipment Failure & Predictive Maintenance

A critical production machine shows abnormal sensor readings.
The system must determine urgency and recommend a maintenance response.
"""

from llm.llm_router import LLMRouter
from agents.supervisor_agent import SupervisorAgent
from utils.logger import console, print_decision_report


PROBLEM = """
CNC Milling Machine #7 (Asset ID: CNC-MIL-007) at Plant B has been flagging abnormal
vibration readings for the past 72 hours. Vibration levels have increased 340% above baseline.
Temperature sensors on the spindle motor show a 12°C rise above normal operating range.
The machine runs 18 hours/day and produces 220 precision aerospace components per shift.
A full unplanned shutdown would halt 40% of Plant B's output and affect 3 downstream assembly lines.
Scheduled preventive maintenance for this machine is not due for another 6 weeks.
Similar failure profiles on CNC-MIL-003 last year resulted in a catastrophic spindle failure,
causing $280,000 in repair costs and 11 days of unplanned downtime.
Current production backlog: 4,200 units due to Boeing in 14 days. No buffer stock available.
"""

DOMAIN = "manufacturing_maintenance"


def run(provider: str = "claude") -> None:
    llm = LLMRouter(provider=provider)
    supervisor = SupervisorAgent(llm=llm, problem_statement=PROBLEM, domain=DOMAIN)
    report = supervisor.run()

    console.print("\n")
    print_decision_report(report.to_dict())

    import os
    os.makedirs("traces", exist_ok=True)
    with open(f"traces/equipment_failure_report_{provider}.md", "w") as f:
        f.write(report.to_markdown())
    console.print(f"\n[dim]Report saved to traces/equipment_failure_report_{provider}.md[/dim]")


if __name__ == "__main__":
    import sys
    provider = sys.argv[1] if len(sys.argv) > 1 else "claude"
    run(provider)
