"""
Test suite for the Multi-Agent Industrial Decision System.

Tests cover:
- Message bus functionality
- Context manager state
- Decision engine report building
- Agent output parsing
- LLM router provider switching
- End-to-end mock pipeline
"""

import pytest
from unittest.mock import MagicMock, patch
from datetime import datetime

from core.message_bus import MessageBus, Message, MessageType
from core.context_manager import ContextManager
from core.decision_engine import DecisionEngine, AgentOutput, DecisionReport


# ── Fixtures ──────────────────────────────────────────────────────────────────

@pytest.fixture
def bus():
    return MessageBus()


@pytest.fixture
def context():
    return ContextManager(
        problem_statement="Test problem: supplier delay on component XR-44.",
        domain="supply_chain",
    )


@pytest.fixture
def mock_llm():
    llm = MagicMock()
    llm.provider = "mock"
    llm.complete.return_value = (
        "SUMMARY: Critical supply chain disruption identified.\n"
        "KEY VARIABLES:\n- Inventory: 18 days\n- Delay: 6 weeks\n"
        "RISKS:\n- Production halt (high)\n- OEM penalty (critical)\n"
        "CONSTRAINTS:\n- No alternative supplier under contract\n"
        "CONFIDENCE: 82%"
    )
    llm.get_token_usage.return_value = 500
    return llm


@pytest.fixture
def sample_outputs():
    return [
        AgentOutput(
            agent_name="Analyst",
            recommendation="Significant inventory shortage expected in 18 days.",
            confidence=0.82,
            rationale="Analysis shows 18-day buffer against 42-day delay.",
            risks=["Production halt (high)", "OEM penalty (critical)"],
        ),
        AgentOutput(
            agent_name="Planner",
            recommendation="Engage alternative supplier and reduce production rate by 20%.",
            confidence=0.78,
            rationale="Strategy A balances cost and timeline feasibility.",
            risks=["Alternative supplier lead time: 2 weeks"],
        ),
        AgentOutput(
            agent_name="Validator",
            recommendation="Verdict: CONDITIONALLY ENDORSED. Compliance check required.",
            confidence=0.75,
            rationale="Plan is sound but needs import regulation check.",
            risks=["Import tariff risk"],
            flags=["No compliance verification in plan"],
        ),
    ]


# ── MessageBus Tests ──────────────────────────────────────────────────────────

class TestMessageBus:
    def test_post_and_retrieve(self, bus):
        msg = Message(sender="Analyst", content="Test message", message_type=MessageType.ANALYSIS)
        bus.post(msg)
        assert len(bus) == 1
        assert bus.get_all()[0].sender == "Analyst"

    def test_filter_by_sender(self, bus):
        bus.post(Message(sender="Analyst", content="A1", message_type=MessageType.ANALYSIS))
        bus.post(Message(sender="Planner", content="P1", message_type=MessageType.PLAN))
        bus.post(Message(sender="Analyst", content="A2", message_type=MessageType.ANALYSIS))
        results = bus.get_by_sender("Analyst")
        assert len(results) == 2

    def test_filter_by_type(self, bus):
        bus.post(Message(sender="Analyst", content="A", message_type=MessageType.ANALYSIS))
        bus.post(Message(sender="Validator", content="V", message_type=MessageType.VALIDATION))
        results = bus.get_by_type(MessageType.ANALYSIS)
        assert len(results) == 1
        assert results[0].content == "A"

    def test_to_context_string_empty(self, bus):
        assert bus.to_context_string() == "(No messages yet)"

    def test_to_context_string_nonempty(self, bus):
        bus.post(Message(sender="X", content="hello", message_type=MessageType.INFO))
        assert "hello" in bus.to_context_string()

    def test_clear(self, bus):
        bus.post(Message(sender="X", content="y", message_type=MessageType.INFO))
        bus.clear()
        assert len(bus) == 0

    def test_get_latest(self, bus):
        for i in range(10):
            bus.post(Message(sender="X", content=str(i), message_type=MessageType.INFO))
        latest = bus.get_latest(3)
        assert len(latest) == 3
        assert latest[-1].content == "9"


# ── ContextManager Tests ──────────────────────────────────────────────────────

class TestContextManager:
    def test_add_and_get_fact(self, context):
        context.add_fact("Analyst", "inventory_days", 18, confidence=0.9)
        assert context.get_fact("inventory_days") == 18

    def test_overwrite_fact(self, context):
        context.add_fact("Analyst", "risk_level", "high")
        context.add_fact("Planner", "risk_level", "critical")
        assert context.get_fact("risk_level") == "critical"

    def test_get_all_facts(self, context):
        context.add_fact("Analyst", "key1", "value1")
        context.add_fact("Planner", "key2", "value2")
        facts = context.get_all_facts()
        assert "key1" in facts and "key2" in facts

    def test_get_facts_by_agent(self, context):
        context.add_fact("Analyst", "a1", "v1")
        context.add_fact("Analyst", "a2", "v2")
        context.add_fact("Planner", "p1", "vp")
        analyst_facts = context.get_facts_by_agent("Analyst")
        assert len(analyst_facts) == 2

    def test_missing_fact_returns_none(self, context):
        assert context.get_fact("nonexistent_key") is None

    def test_to_summary_string(self, context):
        context.add_fact("Analyst", "inventory", "18 days")
        summary = context.to_summary_string()
        assert "PROBLEM" in summary
        assert "inventory" in summary

    def test_advance_iteration(self, context):
        assert context.iteration == 0
        context.advance_iteration()
        assert context.iteration == 1

    def test_snapshot(self, context):
        context.add_fact("X", "k", "v")
        context.snapshot("test")
        assert len(context.get_history()) == 1


# ── DecisionEngine Tests ──────────────────────────────────────────────────────

class TestDecisionEngine:
    def test_build_report(self, context, bus, sample_outputs):
        engine = DecisionEngine(context=context, bus=bus, llm_provider="mock")
        report = engine.build_report(sample_outputs)
        assert isinstance(report, DecisionReport)
        assert report.consensus_confidence > 0
        assert len(report.contributing_agents) == 3

    def test_confidence_is_average(self, context, bus, sample_outputs):
        engine = DecisionEngine(context=context, bus=bus)
        report = engine.build_report(sample_outputs)
        expected = (0.82 + 0.78 + 0.75) / 3
        assert abs(report.consensus_confidence - expected) < 0.001

    def test_risks_are_merged(self, context, bus, sample_outputs):
        engine = DecisionEngine(context=context, bus=bus)
        report = engine.build_report(sample_outputs)
        assert len(report.identified_risks) > 0

    def test_empty_outputs_raises(self, context, bus):
        engine = DecisionEngine(context=context, bus=bus)
        with pytest.raises(ValueError):
            engine.build_report([])

    def test_report_to_dict(self, context, bus, sample_outputs):
        engine = DecisionEngine(context=context, bus=bus)
        report = engine.build_report(sample_outputs)
        d = report.to_dict()
        assert "final_recommendation" in d
        assert "consensus_confidence" in d

    def test_report_to_markdown(self, context, bus, sample_outputs):
        engine = DecisionEngine(context=context, bus=bus)
        report = engine.build_report(sample_outputs)
        md = report.to_markdown()
        assert "## 📋 Decision Report" in md
        assert "Final Recommendation" in md

    def test_report_to_json(self, context, bus, sample_outputs):
        import json
        engine = DecisionEngine(context=context, bus=bus)
        report = engine.build_report(sample_outputs)
        parsed = json.loads(report.to_json())
        assert "final_recommendation" in parsed


# ── LLMRouter Tests ───────────────────────────────────────────────────────────

class TestLLMRouter:
    def test_invalid_provider_raises(self):
        with pytest.raises(Exception):
            from llm.llm_router import LLMRouter
            LLMRouter(provider="nonexistent_llm")

    def test_switch_provider(self):
        from llm.llm_router import LLMRouter
        with patch("llm.llm_router.LLMRouter._build_client") as mock_build:
            mock_build.return_value = MagicMock()
            router = LLMRouter.__new__(LLMRouter)
            router.provider = "claude"
            router._client = MagicMock()
            router.switch_provider("openai")
            assert router.provider == "openai"


# ── Agent Output Tests ────────────────────────────────────────────────────────

class TestAgentOutput:
    def test_agent_output_defaults(self):
        out = AgentOutput(
            agent_name="Test",
            recommendation="Do X",
            confidence=0.9,
            rationale="Because Y",
        )
        assert out.risks == []
        assert out.flags == []

    def test_confidence_clamped(self, context, bus, mock_llm):
        from agents.analyst_agent import AnalystAgent
        agent = AnalystAgent("Analyst", mock_llm, bus, context)
        result = agent.run()
        assert 0.0 <= result.confidence <= 1.0


# ── Integration: Mock Pipeline ────────────────────────────────────────────────

class TestMockPipeline:
    def test_full_pipeline_mock(self, mock_llm):
        """
        End-to-end test using a mocked LLM — verifies the pipeline runs
        without errors and produces a valid DecisionReport.
        """
        from agents.supervisor_agent import SupervisorAgent

        mock_llm.complete.return_value = (
            "SUMMARY: Critical issue identified.\n"
            "KEY VARIABLES:\n- Delay: 6 weeks\n"
            "RISKS:\n- Production halt (high)\n"
            "CONSTRAINTS:\n- No backup\n"
            "CONFIDENCE: 80%\n\n"
            "STRATEGY A: Expedite\n  Steps: source alternative\n"
            "  Timeline: 2 weeks\n  Cost Impact: medium\n  Feasibility: high\n"
            "RECOMMENDED: Strategy A because it's fastest.\n"
            "DEPENDENCIES:\n- Procurement approval\n"
            "CONFIDENCE: 80%\n\n"
            "VERDICT: ENDORSED\n"
            "CRITICAL GAPS: None\n"
            "COMPLIANCE RISKS: None\n"
            "STRESS TEST: Minimal\n"
            "CORRECTIVE ACTIONS: None\n"
            "CONFIDENCE: 78%\n\n"
            "FINAL RECOMMENDATION: Proceed with Strategy A immediately.\n"
            "RATIONALE: Fastest path to resolution.\n"
            "OVERALL CONFIDENCE: 82%\n"
        )

        supervisor = SupervisorAgent(
            llm=mock_llm,
            problem_statement="Supplier delayed delivery of component XR-44 by 6 weeks.",
            domain="supply_chain",
        )
        report = supervisor.run()

        assert isinstance(report, DecisionReport)
        assert report.final_recommendation != ""
        assert 0.0 < report.consensus_confidence <= 1.0
        assert len(report.contributing_agents) >= 3
