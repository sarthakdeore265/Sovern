"""
OpenAI GPT client wrapper with retry logic, token tracking, and error handling.
"""

import time
from typing import Optional
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type
from openai import OpenAI, RateLimitError, APITimeoutError
from utils.config import config
from utils.logger import get_logger

logger = get_logger(__name__)


class OpenAIClient:
    """
    Wrapper around the OpenAI Chat Completions API.
    Supports system prompts, retry on rate limits, and usage tracking.
    """

    def __init__(
        self,
        model: Optional[str] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
    ):
        if not config.llm.openai_api_key:
            raise ValueError("OPENAI_API_KEY is not set in your .env file.")
        self.client = OpenAI(api_key=config.llm.openai_api_key)
        self.model = model or config.llm.openai_model
        self.temperature = temperature if temperature is not None else config.llm.temperature
        self.max_tokens = max_tokens or config.llm.max_tokens
        self.total_tokens_used = 0

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10),
        retry=retry_if_exception_type((RateLimitError, APITimeoutError)),
        reraise=True,
    )
    def complete(self, prompt: str, system_prompt: str = "") -> str:
        """
        Send a prompt and return the model's text response.

        Args:
            prompt: User message to send.
            system_prompt: Optional system-level instruction for the model.

        Returns:
            The model's response as a plain string.
        """
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})

        start = time.time()
        response = self.client.chat.completions.create(
            model=self.model,
            messages=messages,
            temperature=self.temperature,
            max_tokens=self.max_tokens,
        )
        elapsed = time.time() - start

        usage = response.usage
        self.total_tokens_used += usage.total_tokens if usage else 0

        logger.debug(
            f"[OpenAI] model={self.model} | tokens={usage.total_tokens if usage else '?'} | "
            f"latency={elapsed:.2f}s"
        )

        return response.choices[0].message.content.strip()

    def get_token_usage(self) -> int:
        return self.total_tokens_used
