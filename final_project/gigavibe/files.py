from __future__ import annotations

import re
from pathlib import Path

MAX_FILE_SIZE_BYTES = 5 * 1024 * 1024
_FILE_PATTERN = re.compile(r'@::(.+?)::')


class FileError(Exception):
    pass


def _validate_path(p: Path) -> None:
    if not p.exists():
        raise FileError(f'Файл не найден: {p}')
    if not p.is_file():
        raise FileError(f'Не является файлом: {p}')


def _validate_size(p: Path) -> None:
    try:
        size = p.stat().st_size
    except OSError as exc:
        raise FileError(f'Не удалось получить размер файла {p}: {exc}') from exc
    if size > MAX_FILE_SIZE_BYTES:
        raise FileError(f'Файл {p} превышает лимит {MAX_FILE_SIZE_BYTES} байт (размер: {size})')


def _safe_read(p: Path) -> str:
    try:
        return p.read_text(encoding='utf-8')
    except (UnicodeDecodeError, OSError) as exc:
        raise FileError(f'Не удалось прочитать {p}: {exc}') from exc


def read_text_file(path: str | Path) -> str:
    p = Path(path)
    _validate_path(p)
    _validate_size(p)
    return _safe_read(p)


def expand_file_mentions(text: str) -> str:
    if '@::' not in text:
        return text

    parts: list[str] = []
    last_end = 0
    for match in _FILE_PATTERN.finditer(text):
        end = match.start()
        parts.append(text[last_end:end])
        raw_path = match.group(1).strip()
        if not raw_path:
            raise FileError('Пустой путь в маркере @::::')
        parts.append('\n')
        parts.append(read_text_file(raw_path))
        last_end = match.end()
    parts.append(text[last_end:])

    return ''.join(parts).strip()
