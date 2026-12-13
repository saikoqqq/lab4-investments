"""Получение справочной информации об акциях и индексах с Мосбиржи."""

import json
import math
import re
from http.client import HTTPException
from urllib.request import urlopen

BASE_URL = "https://iss.moex.com/iss/engines/stock/markets/"
BOARDS = {"Акции": "shares/boards/TQBR", "Индексы": "index/boards/SNDX"}


def check_code(text: str) -> str:
    """Проверяет тикер и переводит его в верхний регистр."""
    code = text.strip().upper()
    if not re.fullmatch("[A-Z0-9]{2,12}", code):
        raise ValueError("Введите от 2 до 12 латинских букв или цифр.")
    return code


def format_card(data: dict, category: str) -> str:
    """Составляет карточку по двум таблицам из ответа биржи."""
    info = data["securities"]
    if info["data"] == []:
        raise ValueError("Тикер не найден. Проверьте раздел и код.")
    item = dict(zip(info["columns"], info["data"][0]))
    market = data["marketdata"]
    if market["data"] == []:
        return "Биржа пока не передала котировку."
    row = dict(zip(market["columns"], market["data"][0]))
    if category == "Акции":
        price = row["LAST"]
        unit = "руб."
        details = f"Размер лота — {item['LOTSIZE']} шт."
    else:
        price = row["CURRENTVALUE"]
        unit = "п."
        details = "Фондовый индекс"
    title = f"{item['SHORTNAME']} ({item['SECID']})"
    if price is None:
        return f"{title}\nЗначение пока недоступно."
    if not isinstance(price, (int, float)) or not math.isfinite(price):
        raise TypeError
    return (f"{title}\n{price:.2f} {unit}\n{details}\n"
            f"Мосбиржа, {row['SYSTIME']}\nДанные могут запаздывать.")


def get_card(category: str, text: str) -> str:
    """Запрашивает данные по тикеру на выбранном режиме торгов."""
    code = check_code(text)
    url = f"{BASE_URL}{BOARDS[category]}/securities/{code}.json?iss.meta=off"
    try:
        with urlopen(url, timeout=10) as response:
            data = json.load(response)
        return format_card(data, category)
    except (OSError, HTTPException) as error:
        raise ValueError("Биржа недоступна. Повторите позже.") from error
    except (KeyError, IndexError, TypeError, json.JSONDecodeError,
            UnicodeError) as error:
        raise ValueError("Неверный формат ответа биржи.") from error
