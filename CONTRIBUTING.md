# Contributing Guide

Thank you for your interest in contributing to the Multi-Agent Industrial Decision System!

## Getting Started

1. Fork the repository and clone your fork
2. Create a virtual environment: `python -m venv venv && source venv/bin/activate`
3. Install dependencies: `pip install -r requirements.txt`
4. Copy `.env.example` to `.env` and add at least one LLM API key
5. Run tests to confirm everything works: `pytest tests/ -v`

## How to Contribute

### Adding a New Scenario
- Create a new file in `scenarios/` following the pattern in existing scenarios
- Include a realistic, detailed `PROBLEM` string and a `DOMAIN` constant
- Register the scenario in `main.py`'s `SCENARIOS` dict
- Add a brief description to `scenarios/__init__.py`

### Adding a New Agent
- Subclass `BaseAgent` in `agents/`
- Implement `system_prompt` and `run()` (returns `AgentOutput`)
- Register in `agents/__init__.py`
- Wire into `SupervisorAgent` if it should run by default

### Adding a New LLM Provider
- Add a client in `llm/` following `ClaudeClient` as a template
- Add the provider name to `LLMRouter._build_client()`
- Add env vars to `.env.example`

## Code Style

- Follow PEP 8
- Use type hints throughout
- Write docstrings for all public classes and methods
- Keep functions small and focused (single responsibility)

## Tests

All new code must include tests in `tests/`. Use `pytest` and mock LLM calls with `unittest.mock.MagicMock` — never make real API calls in tests.

```bash
pytest tests/ -v --cov=. --cov-report=term-missing
```

## Pull Request Checklist

- [ ] All existing tests pass
- [ ] New tests added for new functionality
- [ ] Docstrings added/updated
- [ ] `.env.example` updated if new env vars added
- [ ] `README.md` updated if user-facing behaviour changes
