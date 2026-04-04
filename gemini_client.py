"""
Google Gemini client wrapper with retry logic, token tracking, and error handling.
"""

import time
from typing import Optional
from tenacity import retry, stop_after_attempt, wait_exponential
import google.generativeai as genai
from utils.config import config
from utils.logger import get_logger

logger = get_logger(__name__)


class GeminiClient:
    """
    Wrapper around Google Generative AI (Gemini) API.
    Supports system prompts via prepended context, retry, and usage tracking.
    """

    def __init__(
        self,
        model: Optional[str] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
    ):
        if not config.llm.google_api_key:
            raise ValueError("GOOGLE_API_KEY is not set in your .env file.")
        genai.configure(api_key=config.llm.google_api_key)
        self.model_name = model or config.llm.gemini_model
        self.temperature = temperature if temperature is not None else config.llm.temperature
        self.max_tokens = max_tokens or config.llm.max_tokens
        self.total_tokens_used = 0

        self.generation_config = genai.GenerationConfig(
            temperature=self.temperature,
            max_output_tokens=self.max_tokens,
        )
        self.model = genai.GenerativeModel(
            model_name=self.model_name,
            generation_config=self.generation_config,
        )

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10),
        reraise=True,
    )
    def complete(self, prompt: str, system_prompt: str = "") -> str:
        """
        Send a prompt and return Gemini's text response.

        Args:
            prompt: User message to send.
            system_prompt: Optional system-level instruction (prepended to prompt).

        Returns:
            The model's response as a plain string.
        """
        full_prompt = f"{system_prompt}\n\n{prompt}" if system_prompt else prompt

        start = time.time()
        response = self.model.generate_content(full_prompt)
        elapsed = time.time() - start

        # Gemini usage metadata (available in some versions)
        try:
            tokens = response.usage_metadata.total_token_count
            self.total_tokens_used += tokens
        except AttributeError:
            tokens = "?"

        logger.debug(
            f"[Gemini] model={self.model_name} | tokens={tokens} | latency={elapsed:.2f}s"
        )

        return response.text.strip()

    def get_token_usage(self) -> int:
        return self.total_tokens_used
