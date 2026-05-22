from __future__ import annotations

import pytest

from gigavibe.chunking import ChunkOptions, iter_chunks


def test_default_paragraph_one() -> None:
    text = 'P1\n\nP2\n\nP3'
    assert list(iter_chunks(text, ChunkOptions())) == ['P1', 'P2', 'P3']


def test_paragraph_n() -> None:
    text = 'A\n\nB\n\nC\n\nD\n\nE'
    chunks = list(iter_chunks(text, ChunkOptions(paragraph=2)))
    assert chunks == ['A\n\nB', 'C\n\nD', 'E']


def test_char_length() -> None:
    chunks = list(iter_chunks('abcdefghij', ChunkOptions(char_length=3)))
    assert chunks == ['abc', 'def', 'ghi', 'j']


def test_empty_text() -> None:
    assert list(iter_chunks('', ChunkOptions())) == []
    assert list(iter_chunks('   ', ChunkOptions())) == []


def test_chunk_options_validation() -> None:
    with pytest.raises(ValueError, match='одновременно'):
        ChunkOptions(paragraph=1, char_length=10)
    with pytest.raises(ValueError, match='paragraph'):
        ChunkOptions(paragraph=0)
    with pytest.raises(ValueError, match='len'):
        ChunkOptions(char_length=-1)


def test_paragraph_with_extra_whitespace() -> None:
    text = '\n\nFirst\n\n\n\nSecond  \n\n  '
    assert list(iter_chunks(text, ChunkOptions())) == ['First', 'Second']
