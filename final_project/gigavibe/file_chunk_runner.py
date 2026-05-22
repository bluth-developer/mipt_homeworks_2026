from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING, Protocol

from gigavibe.chunking import iter_chunks
from gigavibe.commands import QUIT_COMMAND, FileChunkCommand
from gigavibe.files import FileError, read_text_file

if TYPE_CHECKING:
    from gigavibe.config import Config
    from gigavibe.console_io import ConsoleIO

ERROR_PREFIX = 'Ошибка: '


class Asker(Protocol):
    def __call__(self, messages: list[dict[str, str]]) -> str | None: ...


class FileChunkRunner:
    def __init__(self, config: Config, io: ConsoleIO, asker: Asker) -> None:
        self._config = config
        self._io = io
        self._asker = asker

    def run(self, command: FileChunkCommand) -> None:
        prepared = self._prepare()
        if prepared is None:
            return
        content, user_prompt = prepared
        chunks = list(iter_chunks(content, command.options))
        if not chunks:
            self._io.write('Файл пуст или нечего обрабатывать.\n')
            return
        self._process_all(chunks, user_prompt, auto=command.auto)

    def _prepare(self) -> tuple[str, str] | None:
        path_line = self._io.read_line('Введите путь до файла: ')
        if not path_line or not path_line.strip():
            self._io.write('Пустой путь. Выходим из режима.\n')
            return None
        try:
            content = read_text_file(Path(path_line.strip()))
        except FileError as exc:
            self._io.write(f'{ERROR_PREFIX}{exc}\n')
            return None
        prompt_line = self._io.read_line('Что нужно сделать для каждого фрагмента (User Prompt)? ')
        if not prompt_line or not prompt_line.strip():
            self._io.write('Пустой промпт. Выходим из режима.\n')
            return None
        return content, prompt_line.strip()

    def _process_all(self, chunks: list[str], user_prompt: str, *, auto: bool) -> None:
        self._io.write('Принято. Начинаю обработку:\n')
        for idx, chunk in enumerate(chunks):
            if self._process_one(user_prompt, chunk):
                return
            is_last = idx == len(chunks) - 1
            if is_last or auto:
                continue
            if not self._wait_next():
                self._io.write('Режим прерван.\n')
                return
        self._io.write('Обработка файла завершена.\n')

    def _process_one(self, user_prompt: str, chunk: str) -> bool:
        messages: list[dict[str, str]] = [
            {'role': 'system', 'content': self._config.system_prompt},
            {'role': 'user', 'content': f'{user_prompt}\n\n{chunk}'},
        ]
        return self._asker(messages) is None

    def _wait_next(self) -> bool:
        line = self._io.read_line('')
        if line is None:
            return False
        return line.strip() != QUIT_COMMAND
