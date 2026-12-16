"""Provider-agnostic LLM client over the OpenAI-compatible API."""

from typing import Any

from openai import OpenAI
from openai.types.chat import ChatCompletionMessageParam


class LLMClient:
    def __init__(
        self,
        base_url: str,
        chat_model: str,
        embed_model: str,
        guard_model: str = "",
        judge_model: str = "",
        api_key: str = "ollama",
    ):
        # Ollama ignores the key, but the SDK requires one.
        self._client = OpenAI(base_url=base_url.rstrip("/") + "/v1", api_key=api_key)
        self.chat_model = chat_model
        self.embed_model = embed_model
        self.guard_model = guard_model
        self.judge_model = judge_model or chat_model

    def chat(
        self, messages: list[ChatCompletionMessageParam], model: str | None = None, **params: Any
    ) -> str:
        response = self._client.chat.completions.create(
            model=model or self.chat_model, messages=messages, **params
        )
        return response.choices[0].message.content or ""

    def embed(self, texts: list[str]) -> list[list[float]]:
        response = self._client.embeddings.create(model=self.embed_model, input=texts)
        return [item.embedding for item in response.data]
