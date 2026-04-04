# 🤖 Multi-Agent AI System for Industrial Decision Making

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.10%2B-3776AB?style=for-the-badge&logo=python&logoColor=white"/>
  <img src="https://img.shields.io/badge/OpenAI-GPT--4o-412991?style=for-the-badge&logo=openai&logoColor=white"/>
  <img src="https://img.shields.io/badge/Anthropic-Claude-CC785C?style=for-the-badge&logo=anthropic&logoColor=white"/>
  <img src="https://img.shields.io/badge/Google-Gemini-4285F4?style=for-the-badge&logo=google&logoColor=white"/>
  <img src="https://img.shields.io/badge/Tests-pytest-green?style=for-the-badge&logo=pytest&logoColor=white"/>
  <img src="https://img.shields.io/badge/License-MIT-brightgreen?style=for-the-badge"/>
</p>

<p align="center">
  A modular, production-structured framework where specialized AI agents — powered by GPT-4, Claude, and Gemini — collaborate to solve complex industrial decision problems through structured reasoning, iterative refinement, and consensus-driven synthesis.
</p>

---

## 📌 Overview

Traditional industrial automation relies on rigid, rule-based pipelines that struggle with novel, multi-variable problems. This project explores a **collaborative multi-agent architecture** where role-specialized AI agents reason together, challenge each other's outputs, and converge on auditable decisions — mimicking how expert cross-functional teams operate in real industrial environments.

The system is built with clean separation of concerns across four layers: LLM abstraction, core infrastructure, agent logic, and scenario definitions — making it easy to extend with new agents, providers, or problem domains.

---

## ✨ Key Features

| Feature | Description |
|---|---|
| 🔁 **Iterative Consensus Loop** | Agents re-run if confidence is below threshold or the plan is disputed |
| 🧠 **Multi-LLM Support** | Plug-and-play GPT-4o, Claude, Gemini — swap with a single config flag |
| 🤝 **Role-Specialized Agents** | Analyst → Planner → Validator → Supervisor pipeline |
| 📋 **Auditable Decision Reports** | Full provenance: confidence scores, rationale, risks, conflict notes |
| 🏭 **4 Built-in Scenarios** | Supply chain, equipment failure, energy optimization, quality control |
| 🔬 **LLM Comparison Mode** | Benchmark GPT-4 vs Claude vs Gemini on the same problem |
| 🧪 **Full Test Suite** | 20+ unit + integration tests using mocked LLMs — no real API calls needed |
| 🖥️ **Rich CLI** | Beautiful terminal output with agent conversation display and formatted reports |

---

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                        main.py (CLI)                            │
└──────────────────────────────┬──────────────────────────────────┘
                               │
┌──────────────────────────────▼──────────────────────────────────┐
│                    SupervisorAgent                              │
│         (Orchestration · Iteration Control · Synthesis)         │
└──────┬──────────────┬──────────────┬──────────────┬────────────┘
       │              │              │              │
  ┌────▼────┐   ┌─────▼─────┐  ┌────▼────┐   ┌────▼──────┐
  │Analyst  │   │  Planner  │  │Validator│   │Supervisor │
  │  Agent  │   │   Agent   │  │  Agent  │   │ Synthesis │
  └────┬────┘   └─────┬─────┘  └────┬────┘   └────┬──────┘
       │              │              │              │
       └──────────────┴──────────────┴──────────────┘
                               │
          ┌────────────────────┼────────────────────┐
          │                   │                    │
   ┌──────▼──────┐   ┌────────▼───────┐   ┌───────▼────────┐
   │ MessageBus  │   │ContextManager  │   │ DecisionEngine │
   │(Agent chat) │   │(Shared memory) │   │  (Consensus)   │
   └─────────────┘   └────────────────┘   └────────────────┘
                               │
          ┌────────────────────┼─────────────────────┐
          │                   │                     │
   ┌──────▼──────┐   ┌────────▼───────┐   ┌────────▼──────┐
   │ OpenAI      │   │ Claude         │   │ Gemini        │
   │ Client      │   │ Client         │   │ Client        │
   └─────────────┘   └────────────────┘   └───────────────┘
```

> See [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) for full data flow and extension guides.

---

## 🗂️ Project Structure

```
multi-agent-industrial-ai/
│
├── agents/
│   ├── base_agent.py          # Abstract agent — shared LLM, bus, context access
│   ├── analyst_agent.py       # Problem decomposition, risk & variable identification
│   ├── planner_agent.py       # Strategy generation, cost/timeline estimation
│   ├── validator_agent.py     # Critical review, stress test, compliance, verdict
│   └── supervisor_agent.py   # Orchestration, iteration control, final synthesis
│
├── llm/
│   ├── llm_router.py          # Unified LLM interface — swap providers in one line
│   ├── openai_client.py       # GPT-4o wrapper with retry + token tracking
│   ├── claude_client.py       # Claude wrapper with retry + token tracking
│   └── gemini_client.py       # Gemini wrapper with retry + token tracking
│
├── core/
│   ├── message_bus.py         # Ordered inter-agent message log (filter by sender/type)
│   ├── context_manager.py     # Shared working memory with fact store + snapshots
│   └── decision_engine.py     # Consensus model → DecisionReport (dict/JSON/Markdown)
│
├── scenarios/
│   ├── supply_chain_disruption.py   # Supplier delay, inventory shortage
│   ├── equipment_failure.py         # CNC machine failure, maintenance decision
│   ├── energy_optimization.py       # Demand response, energy cost reduction
│   └── quality_control_failure.py  # Defect containment, recall assessment
│
├── evaluation/
│   ├── benchmarks.py          # Latency, confidence, structural completeness metrics
│   └── llm_comparison.py      # Side-by-side GPT vs Claude vs Gemini comparison
│
├── tests/
│   ├── conftest.py            # pytest path setup
│   └── test_agents.py         # 20+ unit + integration tests (mocked LLMs)
│
├── utils/
│   ├── config.py              # Typed config loader from .env
│   └── logger.py              # Rich terminal logging + report printer
│
├── docs/
│   ├── ARCHITECTURE.md        # Deep-dive architecture & extension guide
│   └── CONTRIBUTING.md        # How to add agents, scenarios, providers
│
├── main.py                    # CLI entry point
├── requirements.txt
├── .env.example
├── .gitignore
└── LICENSE
```

---

## 🚀 Getting Started

### Prerequisites

- Python 3.10+
- API key for at least one provider: [OpenAI](https://platform.openai.com), [Anthropic](https://console.anthropic.com), or [Google AI](https://aistudio.google.com)

### Installation

```bash
# 1. Clone the repo
git clone https://github.com/your-username/multi-agent-industrial-ai.git
cd multi-agent-industrial-ai

# 2. Create and activate a virtual environment
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Configure environment
cp .env.example .env
# Edit .env and add your API key(s)
```

### Run a Scenario

```bash
# Supply chain disruption (default: Claude)
python main.py --scenario supply_chain

# Equipment failure using GPT-4
python main.py --scenario equipment --provider openai

# Energy optimization using Gemini
python main.py --scenario energy --provider gemini

# Quality control recall decision
python main.py --scenario quality --provider claude

# Your own custom problem
python main.py --custom "Our cooling system in Plant C has failed." --domain manufacturing

# List all scenarios
python main.py --list
```

### Run LLM Comparison

```bash
# Compare Claude vs GPT-4 on the supply chain scenario
python main.py --compare --scenario supply_chain
```

### Run Tests

```bash
# Full test suite (no API keys needed — uses mocked LLMs)
pytest tests/ -v

# With coverage report
pytest tests/ -v --cov=. --cov-report=term-missing
```

---

## 🧪 Example Agent Conversation

```
╭─ 🤖 Multi-Agent Industrial Decision System ─────────────────────────────────╮
│  Domain: supply_chain | Provider: claude                                     │
╰──────────────────────────────────────────────────────────────────────────────╯

Problem: A tier-1 supplier has announced a 6-week delivery delay on component XR-44...

──────────────────────── Iteration 1 ──────────────────────────────────────────

▶ Analyst
  [Analyst] Critical supply chain disruption: 18-day inventory vs 42-day delay gap.

▶ Planner
  [Planner] Recommended: Strategy A — dual-source with expedited freight. Timeline: 14 days.

▶ Validator
  [Validator] Verdict: CONDITIONALLY ENDORSED — 1 gap found (import tariff check needed).

  Avg confidence: 79% | Threshold: 70% | Verdict: CONDITIONALLY ENDORSED
  ✓ Consensus reached — proceeding to final synthesis.

▶ Supervisor (Final Synthesis)
  [Supervisor] Initiate dual-sourcing immediately; address tariff compliance within 48h.
```

---

## 📊 Preliminary LLM Benchmark

| Metric | GPT-4o | Claude Opus | Gemini 1.5 Pro |
|---|---|---|---|
| Reasoning Depth | ⭐⭐⭐⭐⭐ | ⭐⭐⭐⭐⭐ | ⭐⭐⭐⭐ |
| Instruction Following | ⭐⭐⭐⭐⭐ | ⭐⭐⭐⭐⭐ | ⭐⭐⭐⭐ |
| Structured Output | ⭐⭐⭐⭐ | ⭐⭐⭐⭐⭐ | ⭐⭐⭐⭐ |
| Avg Confidence Score | ~81% | ~84% | ~78% |
| Avg Latency | ~3.4s | ~2.9s | ~2.2s |
| Structural Completeness | 93% | 97% | 89% |

> ⚠️ *Results are scenario-dependent and will vary. Run your own benchmarks with `python main.py --compare`.*

---

## 🔬 Research Questions Explored

1. Does **role specialization** improve decision quality over a single LLM query?
2. Which LLM performs best as an **orchestrator** vs. a sub-agent?
3. How does an **iterative consensus loop** reduce plan errors compared to single-pass?
4. Can agents **self-correct** when given structured adversarial feedback from a validator?
5. How does **prompt engineering for agent personas** affect output specificity and confidence?

---

## 🗺️ Roadmap

- [x] Multi-agent pipeline (Analyst → Planner → Validator → Supervisor)
- [x] Unified LLM router (OpenAI / Claude / Gemini)
- [x] Iterative consensus loop with configurable threshold
- [x] 4 built-in industrial scenarios
- [x] Auditable DecisionReport (dict / JSON / Markdown)
- [x] LLM benchmarking & cross-provider comparison
- [x] Full test suite with mocked LLMs
- [x] Rich terminal CLI
- [ ] RAG — inject domain knowledge docs into agent context
- [ ] Tool-use agents (web search, SQL queries, sensor data APIs)
- [ ] Async parallel agent execution
- [ ] Web UI dashboard (Streamlit / Gradio)
- [ ] Docker containerization
- [ ] Publish benchmark findings

---

## 🤝 Contributing

Contributions are welcome! See [`docs/CONTRIBUTING.md`](docs/CONTRIBUTING.md) for how to add new agents, scenarios, or LLM providers.

```bash
git checkout -b feature/your-feature
# make your changes
pytest tests/ -v
git commit -m "feat: add your feature"
# open a pull request
```

---

## 📚 References

- [AutoGen — Microsoft Research](https://github.com/microsoft/autogen)
- [LangGraph — LangChain](https://github.com/langchain-ai/langgraph)
- [CrewAI](https://github.com/joaomdmoura/crewAI)
- [ReAct: Reasoning + Acting in LLMs (Yao et al., 2022)](https://arxiv.org/abs/2210.03629)
- [Generative Agents (Park et al., 2023)](https://arxiv.org/abs/2304.03442)
- [Chain-of-Thought Prompting (Wei et al., 2022)](https://arxiv.org/abs/2201.11903)

---

## 👤 Author

**Your Name**
- GitHub: [@your-username](https://github.com/your-username)
- LinkedIn: [linkedin.com/in/your-profile](https://linkedin.com/in/your-profile)
- Email: your.email@example.com

---

## 📄 License

MIT License — see [LICENSE](LICENSE) for details.

---

<p align="center">⭐ Star this repo if you found it useful!</p>

---

## 🌐 Deploy to Vercel

### One-click deploy

[![Deploy with Vercel](https://vercel.com/button)](https://vercel.com/new/clone?repository-url=https://github.com/your-username/multi-agent-industrial-ai&env=ANTHROPIC_API_KEY,OPENAI_API_KEY,GOOGLE_API_KEY&envDescription=Add%20at%20least%20one%20LLM%20API%20key&project-name=multi-agent-industrial-ai)

### Manual Vercel deploy

```bash
# Install Vercel CLI
npm i -g vercel

# Login
vercel login

# Add your secrets (at least one LLM key required)
vercel env add ANTHROPIC_API_KEY   # paste your Anthropic key
vercel env add OPENAI_API_KEY      # paste your OpenAI key
vercel env add GOOGLE_API_KEY      # paste your Google key

# Deploy
vercel --prod
```

Your app will be live at `https://your-project.vercel.app` with:
- **Frontend dashboard** at `/`
- **REST API** at `/api/*`

---

## 🖥️ Local Development

### Run the full stack locally

```bash
# Terminal 1 — Start the FastAPI backend
uvicorn api.index:app --reload --port 8000

# Terminal 2 — Serve the frontend (any static server)
cd public && python -m http.server 3000
# Then open http://localhost:3000
```

### Or just run the CLI

```bash
python main.py --scenario supply_chain --provider claude
```

---

## 🔐 Environment Variables (Vercel)

| Variable | Required | Description |
|---|---|---|
| `ANTHROPIC_API_KEY` | One of these | Anthropic Claude key |
| `OPENAI_API_KEY` | One of these | OpenAI GPT key |
| `GOOGLE_API_KEY` | One of these | Google Gemini key |
| `DEFAULT_LLM` | No (default: `claude`) | Default provider |
| `MAX_AGENT_ITERATIONS` | No (default: `3`) | Max re-run cycles |
| `CONSENSUS_THRESHOLD` | No (default: `0.70`) | Confidence threshold |
| `AGENT_TEMPERATURE` | No (default: `0.3`) | LLM temperature |

Set these in Vercel Dashboard → Project → Settings → Environment Variables.
