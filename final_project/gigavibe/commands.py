from __future__ import annotations

import re
from dataclasses import dataclass

from gigavibe.chunking import ChunkOptions

QUIT_COMMAND = r'\q'
RESET_COMMAND = '/reset'
FILE_CHUNK_PREFIXES = ('/file_chunk', '/filechunk')
AUTO_FLAG = '-y'


class CommandError(Exception):
    pass


@dataclass(frozen=True)
class ResetCommand:
    pass


@dataclass(frozen=True)
class QuitCommand:
    pass


@dataclass(frozen=True)
class FileChunkCommand:
    options: ChunkOptions
    auto: bool


@dataclass(frozen=True)
class UserMessage:
    text: str


Command = ResetCommand | QuitCommand | FileChunkCommand | UserMessage

_PARAGRAPH_ARG_RE = re.compile(r'^paragraph=(\d+)$')
_LEN_ARG_RE = re.compile(r'^len=(\d+)$')


def parse_command(line: str) -> Command:
    stripped = line.strip()
    if stripped == QUIT_COMMAND:
        return QuitCommand()
    if stripped == RESET_COMMAND:
        return ResetCommand()
    if stripped.startswith(FILE_CHUNK_PREFIXES):
        return _parse_file_chunk(stripped)
    return UserMessage(text=line)


def _parse_chunk_arg(arg: str) -> tuple[int | None, int | None]:
    paragraph_match = _PARAGRAPH_ARG_RE.match(arg)
    if paragraph_match is not None:
        return int(paragraph_match.group(1)), None
    len_match = _LEN_ARG_RE.match(arg)
    if len_match is not None:
        return None, int(len_match.group(1))
    raise CommandError(f'Неизвестный аргумент команды /file_chunk: {arg!r}')


def _parse_file_chunk(line: str) -> FileChunkCommand:
    args = line.split()[1:]
    paragraph: int | None = None
    char_length: int | None = None
    auto = False

    for arg in args:
        if arg == AUTO_FLAG:
            auto = True
            continue
        new_paragraph, new_len = _parse_chunk_arg(arg)
        if new_paragraph is not None:
            paragraph = new_paragraph
        if new_len is not None:
            char_length = new_len

    try:
        options = ChunkOptions(paragraph=paragraph, char_length=char_length)
    except ValueError as exc:
        raise CommandError(str(exc)) from exc

    return FileChunkCommand(options=options, auto=auto)
