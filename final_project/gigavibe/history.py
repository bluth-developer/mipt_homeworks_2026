from __future__ import annotations

from collections import deque
from dataclasses import dataclass
from typing import Literal

Role = Literal['system', 'user', 'assistant']


@dataclass(frozen=True)
class Message:
    role: Role
    content: str


def _as_dict(message: Message) -> dict[str, str]:
    return {'role': message.role, 'content': message.content}


class History:
    def __init__(
        self,
        system_prompt: str,
        limit_chars: int | None = None,
        limit_messages: int | None = None,
    ) -> None:
        self._system = Message(role='system', content=system_prompt)
        self._messages: deque[Message] = deque()
        self._limit_chars = limit_chars
        self._limit_messages = limit_messages

    def __len__(self) -> int:
        return len(self._messages)

    @property
    def total_chars(self) -> int:
        return sum(len(m.content) for m in self._messages)

    def add(self, role: Role, content: str) -> None:
        if role == 'system':
            raise ValueError('system-сообщения нельзя добавлять через add()')

        if self._limit_chars is not None and len(content) > self._limit_chars:
            cut = -self._limit_chars
            content = content[cut:]

        self._messages.append(Message(role=role, content=content))
        self._trim()

    def reset(self) -> None:
        self._messages.clear()

    def to_openai_messages(self, *, extra_user: str | None = None) -> list[dict[str, str]]:
        result: list[dict[str, str]] = [_as_dict(self._system)]
        result.extend(_as_dict(m) for m in self._messages)
        if extra_user is not None:
            result.append({'role': 'user', 'content': extra_user})
        return result

    def _trim(self) -> None:
        if self._limit_messages is not None:
            while len(self._messages) > self._limit_messages:
                self._messages.popleft()

        if self._limit_chars is not None:
            while self._messages and self.total_chars > self._limit_chars:
                self._messages.popleft()
