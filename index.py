"""
FastAPI backend — Vercel serverless entry point.

Exposes all agent functionality as REST endpoints with Server-Sent Events (SSE)
for real-time agent conversation streaming.

Endpoints:
  GET  /api/health         → health check
  GET  /api/scenarios      → list built-in scenarios
  GET  /api/providers      → list available LLM providers
  POST /api/run            → run a built-in scenario (SSE stream)
  POST /api/custom         → run a custom problem (SSE stream)
"""

import sys
import os
import json
import asyncio
from typing import AsyncGenerator, Optional

# Ensure project root is importable inside Vercel's runtime
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

app = FastAPI(
    title="Multi-Agent Industrial Decision API",
    description="AI-powered industrial decision-making via collaborative LLM agents.",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Scenario registry ─────────────────────────────────────────────────────────

SCENARIOS = {
    "supply_chain": {
        "label": "Supply Chain Disruption",
        "domain": "supply_chain",
        "description": "Tier-1 supplier delays critical component XR-44 by 6 weeks.",
        "icon": "🔗",
    },
    "equipment": {
        "label": "Equipment Failure",
        "domain": "manufacturing_maintenance",
        "description": "CNC milling machine shows abnormal vibration; aerospace parts at risk.",
        "icon": "⚙️",
    },
    "energy": {
        "label": "Energy Optimization",
        "domain": "energy_management",
        "description": "Demand response notice requires 15% load reduction during peak hours.",
        "icon": "⚡",
    },
    "quality": {
        "label": "Quality Control Failure",
        "domain": "quality_control",
        "description": "Batch of pressure regulators may have out-of-spec components.",
        "icon": "🔬",
    },
}

PROVIDERS = [
    {"id": "claude",  "label": "Claude (Anthropic)", "model": "claude-opus-4-5"},
    {"id": "openai",  "label": "GPT-4o (OpenAI)",   "model": "gpt-4o"},
    {"id": "gemini",  "label": "Gemini 1.5 Pro",     "model": "gemini-1.5-pro"},
]

# ── Request / Response Models ─────────────────────────────────────────────────

class RunRequest(BaseModel):
    scenario: str = Field(..., description="Scenario key from /api/scenarios")
    provider: str = Field("claude", description="LLM provider: claude | openai | gemini")

class CustomRunRequest(BaseModel):
    problem: str = Field(..., min_length=20, description="Industrial problem description")
    domain: str = Field("general", description="Problem domain")
    provider: str = Field("claude", description="LLM provider")

# ── SSE helpers ───────────────────────────────────────────────────────────────

def sse_event(data: dict) -> str:
    """Format a dict as an SSE data event."""
    return f"data: {json.dumps(data)}\n\n"

def sse_done() -> str:
    return "data: [DONE]\n\n"

# ── Core streaming pipeline ───────────────────────────────────────────────────

async def stream_pipeline(problem: str, domain: str, provider: str) -> AsyncGenerator[str, None]:
    """
    Run the multi-agent pipeline and yield SSE events as agents produce outputs.
    Each event is a JSON object with: { type, agent, message, confidence, data }
    """
    try:
        # Validate provider key is available
        from utils.config import config
        key_map = {
            "claude": config.llm.anthropic_api_key,
            "openai": config.llm.openai_api_key,
            "gemini": config.llm.google_api_key,
        }
        if not key_map.get(provider):
            yield sse_event({"type": "error", "message": f"API key for '{provider}' not configured."})
            yield sse_done()
            return

        yield sse_event({"type": "start", "message": f"Initialising {provider} agents...", "provider": provider})
        await asyncio.sleep(0.1)

        # Build the pipeline components
        from llm.llm_router import LLMRouter
        from core.message_bus import MessageBus, Message, MessageType
        from core.context_manager import ContextManager
        from core.decision_engine import DecisionEngine, AgentOutput
        from agents.analyst_agent import AnalystAgent
        from agents.planner_agent import PlannerAgent
        from agents.validator_agent import ValidatorAgent
        from utils.config import config as cfg

        llm    = LLMRouter(provider=provider)
        bus    = MessageBus()
        ctx    = ContextManager(problem_statement=problem, domain=domain)
        engine = DecisionEngine(context=ctx, bus=bus, llm_provider=provider)

        analyst   = AnalystAgent("Analyst",   llm, bus, ctx)
        planner   = PlannerAgent("Planner",   llm, bus, ctx)
        validator = ValidatorAgent("Validator", llm, bus, ctx)

        all_outputs: list[AgentOutput] = []
        max_iter = cfg.agent.max_iterations
        threshold = cfg.agent.consensus_threshold

        for iteration in range(1, max_iter + 1):
            yield sse_event({"type": "iteration", "iteration": iteration, "message": f"Starting iteration {iteration}"})
            await asyncio.sleep(0.05)

            # ── Analyst ──────────────────────────────────────────────────────
            yield sse_event({"type": "agent_start", "agent": "Analyst", "color": "#60a5fa"})
            loop = asyncio.get_event_loop()
            analyst_out = await loop.run_in_executor(None, analyst.run)
            all_outputs.append(analyst_out)
            yield sse_event({
                "type": "agent_done",
                "agent": "Analyst",
                "color": "#60a5fa",
                "message": analyst_out.recommendation[:200],
                "confidence": round(analyst_out.confidence * 100),
                "risks": analyst_out.risks[:3],
            })
            await asyncio.sleep(0.05)

            # ── Planner ──────────────────────────────────────────────────────
            yield sse_event({"type": "agent_start", "agent": "Planner", "color": "#34d399"})
            planner_out = await loop.run_in_executor(None, planner.run)
            all_outputs.append(planner_out)
            yield sse_event({
                "type": "agent_done",
                "agent": "Planner",
                "color": "#34d399",
                "message": planner_out.recommendation[:200],
                "confidence": round(planner_out.confidence * 100),
                "risks": planner_out.risks[:3],
            })
            await asyncio.sleep(0.05)

            # ── Validator ─────────────────────────────────────────────────────
            yield sse_event({"type": "agent_start", "agent": "Validator", "color": "#fbbf24"})
            validator_out = await loop.run_in_executor(None, validator.run)
            all_outputs.append(validator_out)
            verdict = ctx.get_fact("verdict") or "UNKNOWN"
            yield sse_event({
                "type": "agent_done",
                "agent": "Validator",
                "color": "#fbbf24",
                "message": validator_out.recommendation[:200],
                "confidence": round(validator_out.confidence * 100),
                "verdict": verdict,
                "flags": validator_out.flags[:3],
            })
            await asyncio.sleep(0.05)

            # ── Consensus check ───────────────────────────────────────────────
            avg_conf = sum(o.confidence for o in all_outputs) / len(all_outputs)
            if avg_conf >= threshold and verdict != "DISPUTED":
                yield sse_event({"type": "consensus", "confidence": round(avg_conf * 100), "message": "Consensus reached ✓"})
                break
            elif verdict == "DISPUTED" and iteration < max_iter:
                yield sse_event({"type": "retry", "message": f"Plan disputed — re-analysing (iteration {iteration + 1})..."})
                ctx.advance_iteration()
            else:
                yield sse_event({"type": "consensus", "confidence": round(avg_conf * 100), "message": "Max iterations reached — synthesising best result."})
                break

        # ── Supervisor synthesis ──────────────────────────────────────────────
        yield sse_event({"type": "agent_start", "agent": "Supervisor", "color": "#c084fc"})

        import re

        def _synthesise():
            task = (
                "Based on all agent outputs:\n"
                + bus.to_context_string()
                + "\n\nProvide:\n"
                "FINAL RECOMMENDATION: (clear 2–3 sentence action)\n"
                "RATIONALE: (why this is optimal)\n"
                "OVERALL CONFIDENCE: (percentage)\n"
            )
            response = llm.complete(prompt=task, system_prompt=(
                "You are the lead industrial decision supervisor. "
                "Synthesise all agent findings into one definitive recommendation."
            ))
            conf_match = re.search(r"OVERALL CONFIDENCE[:\s]+(\d{1,3})%", response, re.IGNORECASE)
            confidence = min(float(conf_match.group(1)) / 100, 1.0) if conf_match else 0.82
            rec_match = re.search(
                r"FINAL RECOMMENDATION[:\s]+(.*?)(?=\nRATIONALE:|$)", response, re.IGNORECASE | re.DOTALL
            )
            recommendation = rec_match.group(1).strip() if rec_match else response[:300]
            return AgentOutput(
                agent_name="Supervisor",
                recommendation=recommendation,
                confidence=confidence,
                rationale=response,
            )

        sup_out = await asyncio.get_event_loop().run_in_executor(None, _synthesise)
        all_outputs.append(sup_out)

        yield sse_event({
            "type": "agent_done",
            "agent": "Supervisor",
            "color": "#c084fc",
            "message": sup_out.recommendation[:300],
            "confidence": round(sup_out.confidence * 100),
        })
        await asyncio.sleep(0.05)

        # ── Final report ──────────────────────────────────────────────────────
        report = engine.build_report(all_outputs)
        yield sse_event({
            "type": "report",
            "data": report.to_dict(),
            "markdown": report.to_markdown(),
        })

    except Exception as exc:
        yield sse_event({"type": "error", "message": str(exc)})

    finally:
        yield sse_done()

# ── Routes ────────────────────────────────────────────────────────────────────

@app.get("/api/health")
async def health():
    return {"status": "ok", "version": "1.0.0"}


@app.get("/api/scenarios")
async def list_scenarios():
    return {"scenarios": SCENARIOS}


@app.get("/api/providers")
async def list_providers():
    return {"providers": PROVIDERS}


@app.post("/api/run")
async def run_scenario(req: RunRequest):
    if req.scenario not in SCENARIOS:
        raise HTTPException(status_code=400, detail=f"Unknown scenario '{req.scenario}'")

    # Import problem from scenario module
    import importlib
    module = importlib.import_module(f"scenarios.{_scenario_module(req.scenario)}")
    problem = module.PROBLEM
    domain  = SCENARIOS[req.scenario]["domain"]

    return StreamingResponse(
        stream_pipeline(problem, domain, req.provider),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        },
    )


@app.post("/api/custom")
async def run_custom(req: CustomRunRequest):
    return StreamingResponse(
        stream_pipeline(req.problem, req.domain, req.provider),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        },
    )


def _scenario_module(key: str) -> str:
    return {
        "supply_chain": "supply_chain_disruption",
        "equipment":    "equipment_failure",
        "energy":       "energy_optimization",
        "quality":      "quality_control_failure",
    }[key]


# Vercel requires the app object to be named `app` at module level.
# Local dev: uvicorn api.index:app --reload
