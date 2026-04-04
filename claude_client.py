"""
Anthropic Claude client wrapper with retry logic, token tracking, and error handling.
"""

import time
from typing import Optional
from tenacity import retry, stop_after_attempt, wait_exponential
import anthropic
from utils.config import config
from utils.logger import get_logger

logger = get_logger(__name__)


class ClaudeClient:
    """
    Wrapper around Anthropic's Messages API.
    Supports system prompts, retry on rate limits, and usage tracking.
    """

    def __init__(
        self,
        model: Optional[str] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
    ):
        if not config.llm.anthropic_api_key:
            raise ValueError("ANTHROPIC_API_KEY is not set in your .env file.")
        self.client = anthropic.Anthropic(api_key=config.llm.anthropic_api_key)
        self.model = model or config.llm.claude_model
        self.temperature = temperature if temperature is not None else config.llm.temperature
        self.max_tokens = max_tokens or config.llm.max_tokens
        self.total_tokens_used = 0

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10),
        reraise=True,
    )
    def complete(self, prompt: str, system_prompt: str = "") -> str:
        """
        Send a prompt and return Claude's text response.

        Args:
            prompt: User message to send.
            system_prompt: Optional system-level instruction.

        Returns:
            The model's response as a plain string.
        """
        kwargs = dict(
            model=self.model,
            max_tokens=self.max_tokens,
            temperature=self.temperature,
            messages=[{"role": "user", "content": prompt}],
        )
        if system_prompt:
            kwargs["system"] = system_prompt

        start = time.time()
        response = self.client.messages.create(**kwargs)
        elapsed = time.time() - start

        usage = response.usage
        tokens = (usage.input_tokens + usage.output_tokens) if usage else 0
        self.total_tokens_used += tokens

        logger.debug(
            f"[Claude] model={self.model} | tokens={tokens} | latency={elapsed:.2f}s"
        )

        return response.content[0].text.strip()

    def get_token_usage(self) -> int:
        return self.total_tokens_used
