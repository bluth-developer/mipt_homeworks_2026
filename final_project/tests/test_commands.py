from __future__ import annotations

import pytest

from gigavibe.commands import (
    CommandError,
    FileChunkCommand,
    QuitCommand,
    ResetCommand,
    UserMessage,
    parse_command,
)

QUIT = r'\q'


def test_parse_quit() -> None:
    assert isinstance(parse_command(QUIT), QuitCommand)


def test_parse_reset() -> None:
    assert isinstance(parse_command('/reset'), ResetCommand)


def test_parse_file_chunk_default() -> None:
    cmd = parse_command('/file_chunk')
    assert isinstance(cmd, FileChunkCommand)
    assert cmd.options.paragraph is None
    assert cmd.options.char_length is None
    assert cmd.auto is False


def test_parse_file_chunk_paragraph_y() -> None:
    cmd = parse_command('/file_chunk paragraph=3 -y')
    assert isinstance(cmd, FileChunkCommand)
    assert cmd.options.paragraph == 3
    assert cmd.auto is True


def test_parse_file_chunk_len() -> None:
    cmd = parse_command('/filechunk len=150')
    assert isinstance(cmd, FileChunkCommand)
    assert cmd.options.char_length == 150


def test_parse_user_message() -> None:
    msg = parse_command('Привет, как дела?')
    assert isinstance(msg, UserMessage)
    assert msg.text == 'Привет, как дела?'


def test_parse_file_chunk_unknown_arg() -> None:
    with pytest.raises(CommandError):
        parse_command('/file_chunk unknown=1')


def test_parse_file_chunk_conflicting_args() -> None:
    with pytest.raises(CommandError):
        parse_command('/file_chunk paragraph=2 len=100')


def test_user_message_preserves_at_mention() -> None:
    msg = parse_command('что в @::/tmp/x::?')
    assert isinstance(msg, UserMessage)
    assert '@::' in msg.text
