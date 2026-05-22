from __future__ import annotations

import re
from collections.abc import Iterator
from dataclasses import dataclass

_PARAGRAPH_SEP = re.compile(r'\n\s*\n')


@dataclass(frozen=True)
class ChunkOptions:
    paragraph: int | None = None
    char_length: int | None = None

    def __post_init__(self) -> None:
        if self.paragraph is not None and self.char_length is not None:
            raise ValueError('Нельзя одновременно задавать paragraph и len')
        if self.paragraph is not None and self.paragraph <= 0:
            raise ValueError('paragraph должен быть положительным')
        if self.char_length is not None and self.char_length <= 0:
            raise ValueError('len должен быть положительным')


def _default(options: ChunkOptions) -> ChunkOptions:
    if options.paragraph is None and options.char_length is None:
        return ChunkOptions(paragraph=1)
    return options


def _iter_by_chars(text: str, size: int) -> Iterator[str]:
    for start in range(0, len(text), size):
        end = start + size
        chunk = text[start:end].strip()
        if chunk:
            yield chunk


def _iter_by_paragraphs(text: str, step: int) -> Iterator[str]:
    paragraphs = [p.strip() for p in _PARAGRAPH_SEP.split(text) if p.strip()]
    for start in range(0, len(paragraphs), step):
        end = start + step
        chunk = '\n\n'.join(paragraphs[start:end]).strip()
        if chunk:
            yield chunk


def iter_chunks(text: str, options: ChunkOptions) -> Iterator[str]:
    options = _default(options)
    if options.char_length is not None:
        return _iter_by_chars(text, options.char_length)
    assert options.paragraph is not None
    return _iter_by_paragraphs(text, options.paragraph)
