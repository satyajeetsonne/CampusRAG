"""Google Gemini text-generation wrapper."""

from typing import Protocol

from google import genai
from google.genai import types


class GeminiResponse(Protocol):
    @property
    def text(self) -> str | None: ...


class GeminiModels(Protocol):
    def generate_content(
        self,
        *,
        model: str,
        contents: str,
        config: types.GenerateContentConfig,
    ) -> GeminiResponse: ...


class GeminiClient(Protocol):
    models: GeminiModels


class GeminiLLM:
    def __init__(
        self,
        *,
        api_key: str,
        model_name: str,
        temperature: float = 0.1,
        client: GeminiClient | None = None,
    ) -> None:
        if not api_key.strip():
            raise ValueError("GEMINI_API_KEY must be configured")
        if not model_name.strip():
            raise ValueError("GEMINI_MODEL must be configured")
        if not 0.0 <= temperature <= 2.0:
            raise ValueError("temperature must be between 0 and 2")
        self._model_name = model_name.strip()
        self._temperature = temperature
        self._client = client if client is not None else genai.Client(api_key=api_key)

    def generate(self, prompt: str) -> str:
        if not prompt.strip():
            raise ValueError("Prompt must not be empty")
        response = self._client.models.generate_content(
            model=self._model_name,
            contents=prompt,
            config=types.GenerateContentConfig(temperature=self._temperature),
        )
        if response.text is None or not response.text.strip():
            raise RuntimeError("Gemini returned an empty response")
        return response.text.strip()
