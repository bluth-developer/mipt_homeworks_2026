from __future__ import annotations

from pathlib import Path

import pytest

from gigavibe import files

UTF8 = 'utf-8'


def test_read_text_file(tmp_path: Path) -> None:
    f = tmp_path / 'a.txt'
    f.write_text('hello', encoding=UTF8)
    assert files.read_text_file(f) == 'hello'


def test_read_text_file_missing(tmp_path: Path) -> None:
    with pytest.raises(files.FileError):
        files.read_text_file(tmp_path / 'no.txt')


def test_read_text_file_too_large(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(files, 'MAX_FILE_SIZE_BYTES', 5)
    big = tmp_path / 'big.txt'
    big.write_text('123456789', encoding=UTF8)
    with pytest.raises(files.FileError, match='превышает'):
        files.read_text_file(big)


def test_read_text_file_directory(tmp_path: Path) -> None:
    with pytest.raises(files.FileError, match='Не является файлом'):
        files.read_text_file(tmp_path)


def test_read_text_file_non_utf8(tmp_path: Path) -> None:
    f = tmp_path / 'bin.txt'
    f.write_bytes(b'\xff\xfe\x00binary')
    with pytest.raises(files.FileError):
        files.read_text_file(f)


def test_expand_no_mentions() -> None:
    assert files.expand_file_mentions('plain text') == 'plain text'


def test_expand_single_mention(tmp_path: Path) -> None:
    f = tmp_path / 'code.py'
    f.write_text('print(1)', encoding=UTF8)
    result = files.expand_file_mentions(f'смотри @::{f}::')
    assert 'смотри' in result
    assert 'print(1)' in result


def test_expand_multiple_mentions(tmp_path: Path) -> None:
    a = tmp_path / 'a.txt'
    a.write_text('AAA', encoding=UTF8)
    b = tmp_path / 'b.txt'
    b.write_text('BBB', encoding=UTF8)
    result = files.expand_file_mentions(f'@::{a}:: и @::{b}::')
    assert 'AAA' in result
    assert 'BBB' in result


def test_expand_missing_file_raises(tmp_path: Path) -> None:
    missing = tmp_path / 'missing.txt'
    with pytest.raises(files.FileError):
        files.expand_file_mentions(f'@::{missing}::')


def test_expand_empty_path_raises() -> None:
    with pytest.raises(files.FileError, match='Пустой путь'):
        files.expand_file_mentions('@::   ::')
