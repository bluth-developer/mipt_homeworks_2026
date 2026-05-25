from __future__ import annotations

import io
from collections.abc import Iterator
from dataclasses import dataclass, field
from pathlib import Path

import pytest

from gigavibe.chat import ChatApp
from gigavibe.commands import QUIT_COMMAND
from gigavibe.config import Config
from gigavibe.llm_client import LLMError

QUIT = f'{QUIT_COMMAND}\n'
ROLE = 'role'
CONTENT = 'content'
USER = 'user'
SYSTEM = 'system'
CapturedMessages = list[list[dict[str, str]]]


@dataclass
class FakeClient:
    reply: str = 'reply'
    tokens: list[str] = field(default_factory=list)
    error: Exception | None = None
    captured: CapturedMessages = field(default_factory=list)

    def complete(self, messages: list[dict[str, str]]) -> str:
        self.captured.append(messages)
        if self.error is not None:
            raise self.error
        return self.reply

    def stream(self, messages: list[dict[str, str]]) -> Iterator[str]:
        self.captured.append(messages)
        if self.error is not None:
            raise self.error
        if self.tokens:
            yield from self.tokens
            return
        yield self.reply


def _make_config() -> Config:
    return Config(
        api_key='k',
        api_host='http://h/',
        model='m',
        temperature=0.5,
        system_prompt='sys',
        limit_chars=None,
        limit_messages=None,
    )


def _run(app_input: str, client: FakeClient, *, use_streaming: bool = True) -> str:
    stdin = io.StringIO(app_input)
    stdout = io.StringIO()
    app = ChatApp(
        _make_config(),
        client,
        stdin=stdin,
        stdout=stdout,
        use_streaming=use_streaming,
    )
    app.run()
    return stdout.getvalue()


def test_quit_command_exits() -> None:
    out = _run(QUIT, FakeClient())
    assert 'GigaVibe' in out


def test_user_message_calls_client_non_stream() -> None:
    client = FakeClient(reply='привет!')
    out = _run(f'Привет\n{QUIT}', client, use_streaming=False)
    assert 'привет!' in out
    assert len(client.captured) == 1
    assert client.captured[0][-1] == {ROLE: USER, CONTENT: 'Привет'}


def test_streaming_outputs_tokens() -> None:
    client = FakeClient(tokens=['hel', 'lo'])
    out = _run(f'hi\n{QUIT}', client)
    assert 'hello' in out


def test_reset_clears_history() -> None:
    client = FakeClient(reply='ok')
    stdin = io.StringIO(f'first\n/reset\nsecond\n{QUIT}')
    stdout = io.StringIO()
    app = ChatApp(
        _make_config(),
        client,
        stdin=stdin,
        stdout=stdout,
        use_streaming=False,
    )
    app.run()
    assert client.captured[-1] == [
        {ROLE: SYSTEM, CONTENT: 'sys'},
        {ROLE: USER, CONTENT: 'second'},
    ]


def test_file_mention_expanded(tmp_path: Path) -> None:
    fp = tmp_path / 'demo.txt'
    fp.write_text('SECRET', encoding='utf-8')
    client = FakeClient(reply='ok')
    _run(f'смотри @::{fp}::\n{QUIT}', client, use_streaming=False)
    sent = client.captured[0][-1][CONTENT]
    assert 'SECRET' in sent
    assert '@::' not in sent


def test_llm_error_does_not_crash() -> None:
    client = FakeClient(error=LLMError('boom'))
    out = _run(f'hi\n{QUIT}', client, use_streaming=False)
    assert 'Ошибка' in out
    assert 'boom' in out


def test_unknown_command_arg_reported() -> None:
    out = _run(f'/file_chunk garbage=1\n{QUIT}', FakeClient())
    assert 'Ошибка' in out


def test_empty_input_ignored() -> None:
    client = FakeClient(reply='r')
    _run(f'   \n{QUIT}', client, use_streaming=False)
    assert not client.captured


def test_file_chunk_processes_chunks(tmp_path: Path) -> None:
    src = tmp_path / 'src.txt'
    src.write_text('P1\n\nP2\n\nP3', encoding='utf-8')
    client = FakeClient(reply='SUMMARY')
    script = f'/file_chunk paragraph=1 -y\n{src}\nкратко суммаризируй\n{QUIT}'
    stdin = io.StringIO(script)
    stdout = io.StringIO()
    app = ChatApp(
        _make_config(),
        client,
        stdin=stdin,
        stdout=stdout,
        use_streaming=False,
    )
    app.run()
    assert len(client.captured) == 3
    for msgs in client.captured:
        assert msgs[-1][ROLE] == USER
        assert 'P' in msgs[-1][CONTENT]
    assert stdout.getvalue().count('SUMMARY') == 3


def test_file_chunk_missing_path(tmp_path: Path) -> None:
    client = FakeClient()
    absent = tmp_path / 'absent.txt'
    script = f'/file_chunk\n{absent}\n{QUIT}'
    stdin = io.StringIO(script)
    stdout = io.StringIO()
    app = ChatApp(_make_config(), client, stdin=stdin, stdout=stdout, use_streaming=False)
    app.run()
    assert 'Ошибка' in stdout.getvalue()
    assert not client.captured


def test_file_chunk_empty_prompt(tmp_path: Path) -> None:
    src = tmp_path / 'src.txt'
    src.write_text('text', encoding='utf-8')
    client = FakeClient()
    stdin = io.StringIO(f'/file_chunk\n{src}\n\n{QUIT}')
    stdout = io.StringIO()
    app = ChatApp(_make_config(), client, stdin=stdin, stdout=stdout, use_streaming=False)
    app.run()
    assert not client.captured


@pytest.mark.timeout(5)
def test_keyboard_interrupt_keeps_loop() -> None:
    class Interrupting(FakeClient):
        def __init__(self) -> None:
            super().__init__()
            self.called = 0

        def complete(self, messages: list[dict[str, str]]) -> str:
            self.called += 1
            if self.called == 1:
                raise KeyboardInterrupt
            return 'second-ok'

    client = Interrupting()
    out = _run(f'first\nsecond\n{QUIT}', client, use_streaming=False)
    assert '[Запрос прерван]' in out
    assert 'second-ok' in out
