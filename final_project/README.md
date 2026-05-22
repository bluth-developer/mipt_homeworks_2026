# GigaVibeMiptCode

Консольный ИИ-ассистент, работающий с любым OpenAI-совместимым API
(Ollama, LM Studio, OpenAI, OpenRouter и т.д.). Поддерживает потоковый
вывод, прикрепление файлов к запросу и интерактивный почанковый режим
обработки больших текстов.

Актуальный текст задания доступен [здесь](https://docs.google.com/document/d/1hjEwsQd8m6-esJA37ZkGNIwK9Rn2edBC0MozFxpqxRg/edit?usp=sharing).

## Возможности

- Чат с LLM с сохранением истории сообщений.
- Контроль длины контекста по количеству символов и/или сообщений
  (`limit_chars`, `limit_messages`). При превышении удаляются самые старые
  сообщения; если одно сообщение длиннее лимита по символам — оно
  обрезается слева.
- Конфигурирование двумя способами: переменные окружения и `config.yaml`.
  ENV имеет приоритет над YAML.
- Прерывание долгого ответа модели сочетанием **Ctrl+C** — пользователь
  возвращается к приглашению ввода.
- Подстановка содержимого файлов в запрос через токен `@::/path/to/file::`
  (лимит 5 МБ на файл, число файлов не ограничено).
- Команда `/file_chunk` — почанковая обработка больших файлов с разными
  стратегиями разбиения и автоматическим режимом `-y`.
- Команда `/reset` — очистка истории и экрана.
- Команда `\q` — выход из режима/программы.
- **Бонус**: streaming-вывод ответа (живая печать по мере генерации).
- **Бонус**: юнит-тесты, покрытие `gigavibe/` — **83%** (54 теста).

## Архитектура

Код разбит на модули с минимальной связанностью:

```
final_project/
├── main.py                  # точка входа, парсинг аргументов
├── gigavibe/
│   ├── config.py            # загрузка/валидация ENV + YAML
│   ├── history.py           # хранение истории, лимиты контекста
│   ├── files.py             # @::path:: подстановка, чтение файлов
│   ├── chunking.py          # стратегии разбиения (paragraph=/len=)
│   ├── commands.py          # парсер команд REPL
│   ├── llm_client.py        # обёртка над openai (sync + streaming)
│   └── chat.py              # REPL-цикл, обработка KeyboardInterrupt
└── tests/                   # pytest, ≥80% покрытия
```

Работа с API, обработка сообщений, файлы и вывод в консоль разнесены по
разным модулям; зависимости направлены от верхнего слоя (`chat.py`) к
утилитам, а не наоборот.

## Установка

Проект использует [uv](https://docs.astral.sh/uv/) (см. `pyproject.toml`
в корне репозитория). Зависимости — `openai`, `pyyaml`.

```bash
# Из корня репозитория
uv sync --all-groups
```

## Конфигурация

Нужно задать как минимум `API_KEY` (или `api_key` в YAML). Поддерживаемые
параметры:

| Параметр          | ENV               | YAML              | Описание                                                |
|-------------------|-------------------|-------------------|---------------------------------------------------------|
| API-ключ          | `API_KEY`         | `api_key`         | Обязателен                                              |
| Адрес сервера     | `API_HOST`        | `api_host`        | По умолчанию `http://localhost:11434/v1/`               |
| Модель            | `MODEL`           | `model`           | По умолчанию `gemma3:270m`                              |
| Температура       | `TEMPERATURE`     | `temperature`     | Вещественное число 0–1, по умолчанию 0.7                |
| Лимит символов    | `LIMIT_CHARS`     | `limit_chars`     | Положительное целое, опционально                        |
| Лимит сообщений   | `LIMIT_MESSAGES`  | `limit_messages`  | Положительное целое, опционально                        |
| Системный промпт  | `SYSTEM_PROMPT`   | `system_prompt`   | Опционально (по спеке — только в YAML, ENV тоже работает) |

ENV переменные **имеют приоритет** над YAML. Если ни тех, ни других нет —
программа выйдет с понятной ошибкой.

Файл `config.yaml` добавлен в корневой `.gitignore` (содержит секреты).
Пример настроек — в [config.example.yaml](config.example.yaml).

### Пример (UNIX)

```bash
export API_KEY=your_key_here
export API_HOST=http://localhost:11434/v1/
export LIMIT_CHARS=2000
uv run python final_project/main.py
```

### Пример (Windows PowerShell)

```powershell
$env:API_KEY = "your_key_here"
$env:API_HOST = "http://localhost:11434/v1/"
$env:LIMIT_CHARS = 2000
uv run python final_project/main.py
```

### Пример (config.yaml)

```yaml
api_key: your_api_key_here
api_host: http://localhost:11434/v1/
model: gemma3:270m
temperature: 0.7
limit_chars: 4000
limit_messages: 20
system_prompt: You are an assistant for Python backend development tasks.
```

## Запуск

```bash
uv run python final_project/main.py
# или указать кастомный путь до конфига:
uv run python final_project/main.py --config /path/to/config.yaml
# отключить streaming:
uv run python final_project/main.py --no-stream
```

## Команды чата

| Команда                                | Описание                                          |
|----------------------------------------|---------------------------------------------------|
| `\q`                                   | Выйти                                             |
| `/reset`                               | Очистить историю и стереть экран                  |
| `/file_chunk`                          | Почанковая обработка файла (по абзацам, default)  |
| `/file_chunk paragraph=N`              | По `N` абзацев в чанке                            |
| `/file_chunk len=N`                    | По `N` символов в чанке                           |
| `/file_chunk paragraph=3 -y`           | Авторежим: модель обработает все чанки подряд     |
| `Ctrl+C`                               | Прервать ожидание ответа модели (только во время ожидания) |

### Прикрепление файлов

Любое сообщение может содержать токены `@::/path/to/file::`. Их содержимое
автоматически подставляется в запрос (текст файла дописывается после
исходного сообщения, маркеры убираются). Лимит размера — **5 МБ**.

Пример:

```
>>> В чём ошибка в моей программе? @::/Users/me/dev/main.py::
```

## Тестирование

```bash
cd final_project
uv run pytest --cov=gigavibe --cov-report=html
# HTML-отчёт: final_project/htmlcov/index.html
```

Текущее покрытие — **83%** (54 теста), что выше требуемых 50%.

## Линтеры и типы

```bash
# Из final_project: ruff с конфигом задания
cd final_project && uv run ruff check --config ruff.toml .

# Из корня: mypy
uv run mypy final_project/gigavibe final_project/main.py
```

Оба проходят без ошибок.

## Обработка ошибок

- Битые/несуществующие/слишком большие файлы — ошибка показывается
  пользователю, запрос **не отправляется** в LLM.
- Ошибки соединения и API LLM (`APIError`, `APIConnectionError`,
  `APITimeoutError`) — пользователь видит сообщение, REPL продолжает работу.
- `KeyboardInterrupt` ловится **только** во время ожидания ответа модели,
  как требует спецификация.
- Некорректные значения конфигурации (отрицательные лимиты, температура вне
  диапазона, нечисловые значения) — программа завершается с понятным
  сообщением до запуска чата.

## Глоссарий по требованиям задания

| Пункт задания                                | Где реализовано                              |
|----------------------------------------------|----------------------------------------------|
| 1. Чат с ИИ                                  | `gigavibe/chat.py`, `gigavibe/llm_client.py` |
| 2. Контроль длины контекста                  | `gigavibe/history.py`                        |
| 3. Конфигурация (ENV/YAML, приоритет ENV)    | `gigavibe/config.py`                         |
| 4. Прерывание `KeyboardInterrupt`            | `gigavibe/chat.py:_handle_user_message`      |
| 5. Прикрепление файлов `@::path::`           | `gigavibe/files.py`                          |
| 6. Почанковый режим `/file_chunk`            | `gigavibe/chunking.py`, `chat.py`            |
| 7. Команда `\q`                              | `gigavibe/commands.py`                       |
| 8. Команда `/reset`                          | `gigavibe/commands.py`, `chat.py:_reset`     |
| Доп. Юнит-тесты ≥50%                         | `tests/` (83%)                               |
| Доп. Streaming                               | `gigavibe/llm_client.py:stream`              |
