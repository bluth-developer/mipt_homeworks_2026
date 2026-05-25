from __future__ import annotations

from typing import TYPE_CHECKING, TextIO

from gigavibe.commands import (
    QUIT_COMMAND,
    Command,
    CommandError,
    FileChunkCommand,
    QuitCommand,
    ResetCommand,
    UserMessage,
    parse_command,
)
from gigavibe.console_io import ConsoleIO
from gigavibe.file_chunk_runner import FileChunkRunner
from gigavibe.files import FileError, expand_file_mentions
from gigavibe.history import History
from gigavibe.llm_client import LLMError

if TYPE_CHECKING:
    from gigavibe.config import Config
    from gigavibe.llm_client import LLMClientProtocol

PROMPT = '>>> '
ASSISTANT_PREFIX = 'Ассистент: '
ERROR_PREFIX = 'Ошибка: '
WELCOME = (
    f'GigaVibeMiptCode. Команды: /reset, /file_chunk [paragraph=N|len=N] [-y], {QUIT_COMMAND}\n'
)
INTERRUPTED = '\n[Запрос прерван]\n'


class ChatApp:
    def __init__(
        self,
        config: Config,
        client: LLMClientProtocol,
        *,
        stdin: TextIO | None = None,
        stdout: TextIO | None = None,
        use_streaming: bool = True,
    ) -> None:
        self._config = config
        self._client = client
        self._io = ConsoleIO(stdin, stdout)
        self._use_streaming = use_streaming
        self._history = History(
            system_prompt=config.system_prompt,
            limit_chars=config.limit_chars,
            limit_messages=config.limit_messages,
        )
        self._chunks = FileChunkRunner(config, self._io, self._ask)

    def run(self) -> None:
        self._io.write(WELCOME)
        while True:
            line = self._io.read_line(PROMPT)
            if line is None:
                self._io.write('\n')
                return
            try:
                command = parse_command(line)
            except CommandError as exc:
                self._io.write(f'{ERROR_PREFIX}{exc}\n')
                continue
            if not self._handle(command):
                return

    def _handle(self, command: Command) -> bool:
        if isinstance(command, QuitCommand):
            return False
        if isinstance(command, ResetCommand):
            self._reset()
            return True
        if isinstance(command, FileChunkCommand):
            self._chunks.run(command)
            return True
        self._handle_user_message(command)
        return True

    def _handle_user_message(self, message: UserMessage) -> None:
        text = message.text.strip()
        if not text:
            return
        try:
            expanded = expand_file_mentions(text)
        except FileError as exc:
            self._io.write(f'{ERROR_PREFIX}{exc}\n')
            return

        self._history.add('user', expanded)
        reply = self._ask(self._history.to_openai_messages())
        if reply:
            self._history.add('assistant', reply)

    def _ask(self, messages: list[dict[str, str]]) -> str | None:
        self._io.write(ASSISTANT_PREFIX)
        try:
            return self._fetch(messages)
        except KeyboardInterrupt:
            self._io.write(INTERRUPTED)
        except LLMError as exc:
            self._io.write(f'\n{ERROR_PREFIX}{exc}\n')
        return None

    def _fetch(self, messages: list[dict[str, str]]) -> str:
        if not self._use_streaming:
            content = self._client.complete(messages)
            self._io.write(f'{content}\n')
            return content
        pieces: list[str] = []
        for token in self._client.stream(messages):
            pieces.append(token)
            self._io.write(token)
        self._io.write('\n')
        return ''.join(pieces)

    def _reset(self) -> None:
        self._history.reset()
        self._io.clear_screen()
        self._io.write('История очищена.\n')
