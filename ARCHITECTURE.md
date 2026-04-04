# 🏗️ Architecture Documentation

## System Overview

The Multi-Agent Industrial Decision System is built on a **layered, modular architecture** where specialized AI agents collaborate through structured communication protocols to solve complex industrial problems.

---

## Layer Breakdown

### Layer 1 — LLM Abstraction (`llm/`)

All LLM calls are routed through the `LLMRouter`, which provides:
- A unified `complete(prompt, system_prompt)` interface
- Runtime provider switching (`switch_provider()`)
- Token usage tracking per session
- Individual wrappers: `OpenAIClient`, `ClaudeClient`, `GeminiClient` — each with retry logic via `tenacity`

```
LLMRouter
  ├── OpenAIClient   → openai SDK → GPT-4o
  ├── ClaudeClient   → anthropic SDK → claude-opus-4-5
  └── GeminiClient   → google-generativeai SDK → gemini-1.5-pro
```

### Layer 2 — Core Infrastructure (`core/`)

Three core components form the backbone of agent collaboration:

| Component | Role |
|---|---|
| `MessageBus` | Ordered in-memory log of all inter-agent messages; filterable by sender, type, or recency |
| `ContextManager` | Shared working memory — stores facts contributed by each agent with confidence scores |
| `DecisionEngine` | Aggregates `AgentOutput` objects into a final `DecisionReport` with consensus confidence |

### Layer 3 — Agent Layer (`agents/`)

Each agent inherits from `BaseAgent` and implements:
- `system_prompt` → defines the agent's persona and constraints
- `run()` → executes reasoning and returns an `AgentOutput`

| Agent | Color | Responsibility |
|---|---|---|
| `AnalystAgent` | 🔵 Blue | Problem decomposition, risk identification, variable extraction |
| `PlannerAgent` | 🟢 Green | Strategy generation, cost/timeline estimation, dependency mapping |
| `ValidatorAgent` | 🟡 Yellow | Critical review, stress testing, compliance checks, verdict |
| `SupervisorAgent` | 🟣 Magenta | Orchestration, iteration control, final synthesis |

### Layer 4 — Scenario Layer (`scenarios/`)

Pre-built industrial problem definitions:

| Scenario | Domain | Key Challenge |
|---|---|---|
| `supply_chain_disruption` | Supply Chain | Supplier delay, inventory shortage, OEM penalties |
| `equipment_failure` | Manufacturing | Predictive maintenance, catastrophic failure prevention |
| `energy_optimization` | Energy | Demand response, cost reduction, grid compliance |
| `quality_control_failure` | Quality / Safety | Defect containment, recall assessment, regulatory compliance |

---

## Agent Communication Protocol

```
Iteration N:
  ┌─────────────────────────────────────────┐
  │              Problem Statement           │
  │           (in ContextManager)           │
  └──────────────────┬──────────────────────┘
                     │
            ┌────────▼────────┐
            │  AnalystAgent   │ ← reads: context
            │  run()          │ → posts: ANALYSIS msg
            │                 │ → writes facts to context
            └────────┬────────┘
                     │
            ┌────────▼────────┐
            │  PlannerAgent   │ ← reads: context + bus (analyst msg)
            │  run()          │ → posts: PLAN msg
            └────────┬────────┘
                     │
            ┌────────▼────────┐
            │ ValidatorAgent  │ ← reads: context + bus (both msgs)
            │  run()          │ → posts: VALIDATION msg + verdict
            └────────┬────────┘
                     │
               Consensus?
              /           \
           YES              NO (< threshold or DISPUTED)
            │               │
            │          Next Iteration (up to max)
            │
   ┌─────────▼──────────┐
   │  SupervisorAgent   │ ← reads: full bus history
   │  _synthesize()     │ → posts: DECISION msg
   └─────────┬──────────┘
             │
   ┌─────────▼──────────┐
   │   DecisionEngine   │ → builds DecisionReport
   └────────────────────┘
```

---

## Consensus Mechanism

The system uses a **weighted confidence consensus** model:

1. Each agent returns a `confidence` score (0.0–1.0) with its output
2. The `DecisionEngine` computes the average confidence across all agent outputs
3. If `avg_confidence >= CONSENSUS_THRESHOLD` and `verdict != "DISPUTED"` → accept and finalize
4. Otherwise → trigger a new iteration (up to `MAX_AGENT_ITERATIONS`)

The `ValidatorAgent` penalizes its own confidence by 30% when issuing a `DISPUTED` verdict, which helps drive re-iterations when the plan is genuinely problematic.

---

## Adding a New Agent

```python
# agents/my_custom_agent.py
from agents.base_agent import BaseAgent
from core.decision_engine import AgentOutput
from core.message_bus import MessageType

class MyCustomAgent(BaseAgent):
    ROLE_COLOR = "bright_red"

    @property
    def system_prompt(self) -> str:
        return "You are a specialist in X. Your role is to..."

    def run(self) -> AgentOutput:
        task = "Analyze the problem from the perspective of X..."
        prompt = self._build_prompt(task)
        response = self.think(prompt)

        self.post("My finding: ...", MessageType.INFO, confidence=0.8)

        return AgentOutput(
            agent_name=self.name,
            recommendation="...",
            confidence=0.8,
            rationale=response,
        )
```

Then register it in `SupervisorAgent.__init__()` and call `agent.run()` in the pipeline loop.

---

## Adding a New Scenario

```python
# scenarios/my_scenario.py
from llm.llm_router import LLMRouter
from agents.supervisor_agent import SupervisorAgent
from utils.logger import console, print_decision_report

PROBLEM = """
Describe your industrial problem in detail here.
Include: quantities, timelines, constraints, costs, and consequences.
"""

DOMAIN = "your_domain"

def run(provider: str = "claude") -> None:
    llm = LLMRouter(provider=provider)
    supervisor = SupervisorAgent(llm=llm, problem_statement=PROBLEM, domain=DOMAIN)
    report = supervisor.run()
    print_decision_report(report.to_dict())
```

Then register it in `main.py`'s `SCENARIOS` dict.

---

## Data Flow Summary

```
User Input (problem statement)
        ↓
  ContextManager (stores problem + domain)
        ↓
  SupervisorAgent.run()
    ├── AnalystAgent.run()   → AgentOutput → MessageBus + ContextManager
    ├── PlannerAgent.run()   → AgentOutput → MessageBus + ContextManager
    ├── ValidatorAgent.run() → AgentOutput → MessageBus + ContextManager
    └── _synthesize()        → AgentOutput → MessageBus
        ↓
  DecisionEngine.build_report([all outputs])
        ↓
  DecisionReport (dict / JSON / Markdown)
```
