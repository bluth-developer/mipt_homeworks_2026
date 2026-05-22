from __future__ import annotations

from collections.abc import Iterator
from typing import TYPE_CHECKING, Any, Protocol, cast

from openai import APIConnectionError, APIError, APITimeoutError, OpenAI
from openai.types.chat import ChatCompletionMessageParam

if TYPE_CHECKING:
    from gigavibe.config import Config


class LLMError(Exception):
    pass


class LLMClientProtocol(Protocol):
    def complete(self, messages: list[dict[str, str]]) -> str: ...

    def stream(self, messages: list[dict[str, str]]) -> Iterator[str]: ...


def _wrap_api_call(exc: BaseException) -> LLMError:
    if isinstance(exc, (APIConnectionError, APITimeoutError)):
        return LLMError(f'Не удалось подключиться к LLM: {exc}')
    return LLMError(f'Ошибка LLM: {exc}')


def _extract_token(event: Any) -> str | None:
    if not event.choices:
        return None
    delta = event.choices[0].delta
    token = getattr(delta, 'content', None)
    return token if token else None


class OpenAILLMClient:
    def __init__(self, config: Config) -> None:
        self._config = config
        self._client = OpenAI(api_key=config.api_key, base_url=config.api_host)

    def complete(self, messages: list[dict[str, str]]) -> str:
        response = self._safe_create(messages, stream=False)
        try:
            content = response.choices[0].message.content
        except (IndexError, AttributeError) as exc:
            raise LLMError(f'Неожиданный ответ LLM: {exc}') from exc
        return content or ''

    def stream(self, messages: list[dict[str, str]]) -> Iterator[str]:
        response = self._safe_create(messages, stream=True)
        try:
            for event in response:
                token = _extract_token(event)
                if token is not None:
                    yield token
        except APIError as exc:
            raise LLMError(f'Ошибка LLM при стриминге: {exc}') from exc

    def _safe_create(self, messages: list[dict[str, str]], *, stream: bool) -> Any:
        try:
            return self._client.chat.completions.create(
                model=self._config.model,
                messages=cast('list[ChatCompletionMessageParam]', messages),
                temperature=self._config.temperature,
                stream=stream,
            )
        except APIError as exc:
            raise _wrap_api_call(exc) from exc
