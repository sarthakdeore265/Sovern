"""
Unified LLM Router — a single interface to swap between OpenAI, Claude, and Gemini.
Agents use this class exclusively, never calling provider clients directly.
"""

from typing import Optional, Literal
from utils.config import config
from utils.logger import get_logger

logger = get_logger(__name__)

Provider = Literal["openai", "claude", "gemini"]


class LLMRouter:
    """
    Factory and unified interface for all LLM providers.

    Usage:
        llm = LLMRouter(provider="claude")
        response = llm.complete("What is the capital of France?")
    """

    def __init__(
        self,
        provider: Optional[Provider] = None,
        model: Optional[str] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
    ):
        self.provider = provider or config.llm.default_provider
        self._client = self._build_client(model, temperature, max_tokens)
        logger.info(f"LLMRouter initialized with provider=[bold]{self.provider}[/bold]")

    def _build_client(self, model, temperature, max_tokens):
        if self.provider == "openai":
            from llm.openai_client import OpenAIClient
            return OpenAIClient(model=model, temperature=temperature, max_tokens=max_tokens)
        elif self.provider == "claude":
            from llm.claude_client import ClaudeClient
            return ClaudeClient(model=model, temperature=temperature, max_tokens=max_tokens)
        elif self.provider == "gemini":
            from llm.gemini_client import GeminiClient
            return GeminiClient(model=model, temperature=temperature, max_tokens=max_tokens)
        else:
            raise ValueError(
                f"Unknown provider: '{self.provider}'. Choose from: openai, claude, gemini"
            )

    def complete(self, prompt: str, system_prompt: str = "") -> str:
        """
        Route a completion request to the configured LLM provider.

        Args:
            prompt: The user-facing prompt.
            system_prompt: Optional role/instruction context.

        Returns:
            LLM response as a plain string.
        """
        return self._client.complete(prompt=prompt, system_prompt=system_prompt)

    def get_token_usage(self) -> int:
        """Return total tokens used in this session."""
        return self._client.get_token_usage()

    def switch_provider(self, provider: Provider) -> None:
        """Hot-swap the LLM provider at runtime."""
        logger.info(f"Switching provider: {self.provider} → {provider}")
        self.provider = provider
        self._client = self._build_client(None, None, None)
