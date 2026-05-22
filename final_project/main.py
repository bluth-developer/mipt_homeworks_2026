from __future__ import annotations

import argparse
import sys
from pathlib import Path

from gigavibe.chat import ChatApp
from gigavibe.config import ConfigError, load_config
from gigavibe.llm_client import OpenAILLMClient


def _parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description='GigaVibeMiptCode — консольный ИИ-ассистент')
    parser.add_argument(
        '--config',
        type=Path,
        default=None,
        help='Путь до config.yaml (по умолчанию ./config.yaml)',
    )
    parser.add_argument(
        '--no-stream',
        action='store_true',
        help='Отключить streaming-вывод ответа модели',
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = _parse_args(sys.argv[1:] if argv is None else argv)
    try:
        config = load_config(config_path=args.config)
    except ConfigError as exc:
        print(f'Ошибка конфигурации: {exc}', file=sys.stderr)
        return 2

    client = OpenAILLMClient(config)
    app = ChatApp(config, client, use_streaming=not args.no_stream)
    app.run()
    return 0


if __name__ == '__main__':
    sys.exit(main())
