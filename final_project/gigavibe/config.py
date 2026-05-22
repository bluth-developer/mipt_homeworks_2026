from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

DEFAULT_API_HOST = 'http://localhost:11434/v1/'
DEFAULT_MODEL = 'gemma3:270m'
DEFAULT_TEMPERATURE = 0.7
DEFAULT_SYSTEM_PROMPT = 'You are a helpful AI assistant. Answer concisely and clearly.'
TEMPERATURE_MIN = 0
TEMPERATURE_MAX = 1


class ConfigError(Exception):
    pass


@dataclass(frozen=True)
class Config:
    api_key: str
    api_host: str
    model: str
    temperature: float
    system_prompt: str
    limit_chars: int | None
    limit_messages: int | None


def _load_yaml(path: Path) -> dict[str, Any]:
    if not path.is_file():
        return {}
    try:
        with path.open('r', encoding='utf-8') as fp:
            raw = yaml.safe_load(fp)
    except (yaml.YAMLError, OSError) as exc:
        raise ConfigError(f'Не удалось прочитать {path}: {exc}') from exc

    if raw is None:
        return {}
    if not isinstance(raw, dict):
        raise ConfigError(f'Содержимое {path} должно быть YAML-объектом')
    return raw


def _coerce_int(value: Any, field: str) -> int | None:
    if value is None or value == '':
        return None
    try:
        result = int(value)
    except (TypeError, ValueError) as exc:
        raise ConfigError(f'Поле {field} должно быть целым числом, получено: {value!r}') from exc
    if result <= 0:
        raise ConfigError(f'Поле {field} должно быть положительным, получено: {result}')
    return result


def _coerce_float(value: Any, field: str, default: float) -> float:
    if value is None or value == '':
        return default
    try:
        result = float(value)
    except (TypeError, ValueError) as exc:
        raise ConfigError(f'Поле {field} должно быть числом, получено: {value!r}') from exc
    if not TEMPERATURE_MIN <= result <= TEMPERATURE_MAX:
        raise ConfigError(f'Поле {field} должно быть в диапазоне [0, 1], получено: {result}')
    return result


Env = dict[str, str]
YamlData = dict[str, Any]


def _pick(env_key: str, yaml_key: str, env: Env, yaml_data: YamlData) -> Any:
    if env_key in env and env[env_key] != '':
        return env[env_key]
    return yaml_data.get(yaml_key)


def _ensure_str(value: Any, field: str, default: str | None = None) -> str:
    if value is None or value == '':
        if default is None:
            raise ConfigError(f'{field} не задан')
        return default
    if not isinstance(value, str):
        raise ConfigError(f'{field} должен быть строкой')
    return value


def _has_any_env(env: Env) -> bool:
    return any(env.get(k) for k in ('API_KEY', 'API_HOST', 'LIMIT_CHARS', 'LIMIT_MESSAGES'))


def load_config(
    config_path: Path | None = None,
    env: Env | None = None,
) -> Config:
    env = dict(os.environ) if env is None else env
    path = Path('config.yaml') if config_path is None else config_path
    yaml_data = _load_yaml(path)

    if not yaml_data and not _has_any_env(env):
        raise ConfigError(
            'Не найдено настроек: ни config.yaml, ни переменных окружения.\n'
            'Создайте config.yaml (см. config.example.yaml) или задайте API_KEY, API_HOST.'
        )

    api_key = _ensure_str(_pick('API_KEY', 'api_key', env, yaml_data), 'API_KEY')
    api_host = _ensure_str(
        _pick('API_HOST', 'api_host', env, yaml_data),
        'api_host',
        DEFAULT_API_HOST,
    )
    model = _ensure_str(_pick('MODEL', 'model', env, yaml_data), 'model', DEFAULT_MODEL)
    system_prompt = _ensure_str(
        _pick('SYSTEM_PROMPT', 'system_prompt', env, yaml_data),
        'system_prompt',
        DEFAULT_SYSTEM_PROMPT,
    )

    limit_chars = _coerce_int(_pick('LIMIT_CHARS', 'limit_chars', env, yaml_data), 'limit_chars')
    limit_messages = _coerce_int(
        _pick('LIMIT_MESSAGES', 'limit_messages', env, yaml_data)
        or _pick('LIMIT_MESSAGE', 'limit_message', env, yaml_data),
        'limit_messages',
    )
    temperature = _coerce_float(
        _pick('TEMPERATURE', 'temperature', env, yaml_data),
        'temperature',
        DEFAULT_TEMPERATURE,
    )

    return Config(
        api_key=api_key,
        api_host=api_host,
        model=model,
        temperature=temperature,
        system_prompt=system_prompt,
        limit_chars=limit_chars,
        limit_messages=limit_messages,
    )
