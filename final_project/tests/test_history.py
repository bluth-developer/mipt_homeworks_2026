from __future__ import annotations

from typing import Literal

import pytest

from gigavibe.history import History

SYS = 'sys'
USER: Literal['user'] = 'user'
ASSISTANT: Literal['assistant'] = 'assistant'
SYSTEM: Literal['system'] = 'system'
ROLE = 'role'
CONTENT = 'content'


def _contents(messages: list[dict[str, str]], *, skip_system: bool = True) -> list[str]:
    if skip_system:
        return [m[CONTENT] for m in messages if m[ROLE] != SYSTEM]
    return [m[CONTENT] for m in messages]


def test_basic_add_and_export() -> None:
    h = History(system_prompt=SYS)
    h.add(USER, 'hi')
    h.add(ASSISTANT, 'hello')
    assert h.to_openai_messages() == [
        {ROLE: SYSTEM, CONTENT: SYS},
        {ROLE: USER, CONTENT: 'hi'},
        {ROLE: ASSISTANT, CONTENT: 'hello'},
    ]


def test_limit_messages_drops_oldest() -> None:
    h = History(system_prompt=SYS, limit_messages=2)
    h.add(USER, 'a')
    h.add(ASSISTANT, 'b')
    h.add(USER, 'c')
    assert _contents(h.to_openai_messages(), skip_system=False) == [SYS, 'b', 'c']


def test_limit_chars_drops_until_fits() -> None:
    h = History(system_prompt=SYS, limit_chars=10)
    h.add(USER, 'aaaa')
    h.add(ASSISTANT, 'bb')
    h.add(USER, 'cccc')
    h.add(ASSISTANT, 'dd')
    assert 'aaaa' not in _contents(h.to_openai_messages())


def test_long_message_truncated_left() -> None:
    h = History(system_prompt=SYS, limit_chars=5)
    h.add(USER, '1234567890')
    assert _contents(h.to_openai_messages()) == ['67890']


def test_reset_clears_history_but_keeps_system() -> None:
    h = History(system_prompt=SYS)
    h.add(USER, 'x')
    h.reset()
    assert h.to_openai_messages() == [{ROLE: SYSTEM, CONTENT: SYS}]


def test_system_role_rejected() -> None:
    h = History(system_prompt=SYS)
    with pytest.raises(ValueError, match=SYSTEM):
        h.add(SYSTEM, 'nope')


def test_extra_user_message_not_persisted() -> None:
    h = History(system_prompt=SYS)
    h.add(USER, 'one')
    msgs = h.to_openai_messages(extra_user='temp')
    assert msgs[-1] == {ROLE: USER, CONTENT: 'temp'}
    assert all(m[CONTENT] != 'temp' for m in h.to_openai_messages())


def test_total_chars_property() -> None:
    h = History(system_prompt=SYS)
    h.add(USER, 'ab')
    h.add(ASSISTANT, 'cde')
    assert h.total_chars == 5
    assert len(h) == 2
