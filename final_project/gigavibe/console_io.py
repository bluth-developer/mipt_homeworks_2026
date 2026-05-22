from __future__ import annotations

import os
import sys
from typing import TextIO


class ConsoleIO:
    def __init__(self, stdin: TextIO | None = None, stdout: TextIO | None = None) -> None:
        self._stdin = sys.stdin if stdin is None else stdin
        self._stdout = sys.stdout if stdout is None else stdout

    def write(self, text: str) -> None:
        self._stdout.write(text)
        self._stdout.flush()

    def read_line(self, prompt: str) -> str | None:
        try:
            return self._do_read(prompt)
        except EOFError:
            return None

    def clear_screen(self) -> None:
        if hasattr(self._stdout, 'isatty') and self._stdout.isatty():
            os.system('cls' if os.name == 'nt' else 'clear')
        else:
            self._stdout.write('\n' * 3)

    def _do_read(self, prompt: str) -> str | None:
        if self._stdin is sys.stdin and prompt:
            return input(prompt)
        if prompt:
            self.write(prompt)
        line = self._stdin.readline()
        if not line:
            return None
        return line.rstrip('\n')
