from __future__ import annotations

from pathlib import Path

import pytest

from gigavibe.config import (
    DEFAULT_API_HOST,
    DEFAULT_SYSTEM_PROMPT,
    ConfigError,
    load_config,
)

CONFIG_NAME = 'config.yaml'


def _write_yaml(path: Path, body: str) -> Path:
    path.write_text(body, encoding='utf-8')
    return path


def test_load_from_yaml(tmp_path: Path) -> None:
    cfg_path = _write_yaml(
        tmp_path / CONFIG_NAME,
        'api_key: secret\napi_host: http://h/v1/\nlimit_chars: 100\nlimit_message: 5\n',
    )
    cfg = load_config(config_path=cfg_path, env={})
    assert cfg.api_key == 'secret'
    assert cfg.api_host == 'http://h/v1/'
    assert cfg.limit_chars == 100
    assert cfg.limit_messages == 5
    assert cfg.system_prompt == DEFAULT_SYSTEM_PROMPT


def test_env_overrides_yaml(tmp_path: Path) -> None:
    cfg_path = _write_yaml(
        tmp_path / CONFIG_NAME,
        'api_key: from_yaml\napi_host: http://yaml/\n',
    )
    cfg = load_config(
        config_path=cfg_path,
        env={'API_KEY': 'from_env', 'API_HOST': 'http://env/'},
    )
    assert cfg.api_key == 'from_env'
    assert cfg.api_host == 'http://env/'


def test_env_only_no_yaml(tmp_path: Path) -> None:
    cfg = load_config(
        config_path=tmp_path / 'absent.yaml',
        env={'API_KEY': 'k', 'LIMIT_CHARS': '50'},
    )
    assert cfg.api_key == 'k'
    assert cfg.api_host == DEFAULT_API_HOST
    assert cfg.limit_chars == 50


def test_no_env_no_yaml_raises(tmp_path: Path) -> None:
    with pytest.raises(ConfigError):
        load_config(config_path=tmp_path / 'absent.yaml', env={})


def test_invalid_temperature(tmp_path: Path) -> None:
    cfg_path = _write_yaml(
        tmp_path / CONFIG_NAME,
        'api_key: k\ntemperature: 2.5\n',
    )
    with pytest.raises(ConfigError):
        load_config(config_path=cfg_path, env={})


def test_invalid_limit_chars(tmp_path: Path) -> None:
    with pytest.raises(ConfigError):
        load_config(
            config_path=tmp_path / 'absent.yaml',
            env={'API_KEY': 'k', 'LIMIT_CHARS': 'not-a-number'},
        )


def test_yaml_not_a_dict(tmp_path: Path) -> None:
    cfg_path = _write_yaml(tmp_path / CONFIG_NAME, '- 1\n- 2\n')
    with pytest.raises(ConfigError):
        load_config(config_path=cfg_path, env={})


def test_missing_api_key(tmp_path: Path) -> None:
    cfg_path = _write_yaml(tmp_path / CONFIG_NAME, 'api_host: http://h/\n')
    with pytest.raises(ConfigError):
        load_config(config_path=cfg_path, env={})


def test_negative_limit(tmp_path: Path) -> None:
    cfg_path = _write_yaml(
        tmp_path / CONFIG_NAME,
        'api_key: k\nlimit_chars: -1\n',
    )
    with pytest.raises(ConfigError):
        load_config(config_path=cfg_path, env={})
