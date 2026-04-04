"""
Central configuration management using environment variables.
Loads .env file and provides typed access to all settings.
"""

import os
from dataclasses import dataclass, field
from dotenv import load_dotenv

load_dotenv()


@dataclass
class LLMConfig:
    openai_api_key: str = field(default_factory=lambda: os.getenv("OPENAI_API_KEY", ""))
    anthropic_api_key: str = field(default_factory=lambda: os.getenv("ANTHROPIC_API_KEY", ""))
    google_api_key: str = field(default_factory=lambda: os.getenv("GOOGLE_API_KEY", ""))
    default_provider: str = field(default_factory=lambda: os.getenv("DEFAULT_LLM", "claude"))
    temperature: float = field(default_factory=lambda: float(os.getenv("AGENT_TEMPERATURE", "0.3")))
    max_tokens: int = field(default_factory=lambda: int(os.getenv("MAX_TOKENS", "2048")))
    openai_model: str = field(default_factory=lambda: os.getenv("OPENAI_MODEL", "gpt-4o"))
    claude_model: str = field(default_factory=lambda: os.getenv("CLAUDE_MODEL", "claude-opus-4-5"))
    gemini_model: str = field(default_factory=lambda: os.getenv("GEMINI_MODEL", "gemini-1.5-pro"))


@dataclass
class AgentConfig:
    max_iterations: int = field(default_factory=lambda: int(os.getenv("MAX_AGENT_ITERATIONS", "5")))
    consensus_threshold: float = field(default_factory=lambda: float(os.getenv("CONSENSUS_THRESHOLD", "0.7")))
    enable_memory: bool = field(default_factory=lambda: os.getenv("ENABLE_MEMORY", "true").lower() == "true")


@dataclass
class AppConfig:
    log_level: str = field(default_factory=lambda: os.getenv("LOG_LEVEL", "INFO"))
    output_format: str = field(default_factory=lambda: os.getenv("OUTPUT_FORMAT", "rich"))  # rich | json | markdown
    save_traces: bool = field(default_factory=lambda: os.getenv("SAVE_TRACES", "false").lower() == "true")
    traces_dir: str = field(default_factory=lambda: os.getenv("TRACES_DIR", "traces"))


@dataclass
class Config:
    llm: LLMConfig = field(default_factory=LLMConfig)
    agent: AgentConfig = field(default_factory=AgentConfig)
    app: AppConfig = field(default_factory=AppConfig)


# Singleton config instance
config = Config()
