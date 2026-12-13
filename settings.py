"""Сохранение выбранного раздела для каждого пользователя Telegram."""

import json
from pathlib import Path

from market import SECTIONS

FILE = Path(__file__).with_name("settings.json")


def load_settings(path: Path = FILE) -> dict[str, str]:
    """Читает настройки и проверяет названия разделов."""
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return {}
    except (OSError, ValueError) as error:
        raise ValueError("Не удалось прочитать настройки.") from error
    if not isinstance(data, dict) or not all(
        isinstance(value, str) and value in SECTIONS for value in data.values()
    ):
        raise ValueError("Проверьте содержимое settings.json.")
    return data


def save_settings(data: dict[str, str], path: Path = FILE) -> None:
    """Заменяет старый файл после успешной записи нового."""
    temp = path.with_suffix(".tmp")
    try:
        text = json.dumps(data, ensure_ascii=False, indent=4)
        temp.write_text(text, encoding="utf-8")
        temp.replace(path)
    except OSError as error:
        raise ValueError("Не удалось сохранить настройки.") from error
