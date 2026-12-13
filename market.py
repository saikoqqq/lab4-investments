"""Получение справочной информации об акциях и индексах трёх бирж."""

import json
import math
import re
from datetime import datetime, timezone
from urllib.error import HTTPError
from http.client import HTTPException
from urllib.request import Request, urlopen

BASE_URL = "https://iss.moex.com/iss/engines/stock/markets/"
BOARDS = {"Акции": "shares/boards/TQBR", "Индексы": "index/boards/SNDX"}
US_MARKETS = {"Nasdaq": ("NMS", "NGM", "NCM"), "NYSE": ("NYQ",)}
SECTIONS = list(BOARDS) + list(US_MARKETS)
US_URL = "https://query1.finance.yahoo.com/v8/finance/chart/"


def check_code(text: str) -> str:
    """Проверяет тикер и переводит его в верхний регистр."""
    code = text.strip().upper()
    if not re.fullmatch("[A-Z0-9]{1,12}", code):
        raise ValueError("Введите от 1 до 12 латинских букв или цифр.")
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
    return (f"{title}\n{price:.2f} {unit}  ·  {details}\n\n"
            f"Мосбиржа  ·  {row['SYSTIME']} МСК\n"
            "Данные могут запаздывать.")


def format_us(data: dict, category: str) -> str:
    """Проверяет площадку и составляет карточку американской акции."""
    chart = data["chart"]
    if not chart["result"]:
        raise ValueError("Акция не найдена. Проверьте тикер.")
    item = chart["result"][0]["meta"]
    if item["instrumentType"] != "EQUITY":
        raise ValueError("Введите тикер акции.")
    if item["exchangeName"] not in US_MARKETS[category]:
        raise ValueError(f"Эта акция не на {category}. Смените биржу.")
    price = item.get("regularMarketPrice")
    if price is None:
        return "Цена пока недоступна."
    if not isinstance(price, (int, float)) or not math.isfinite(price):
        raise TypeError
    date = datetime.fromtimestamp(item["regularMarketTime"], timezone.utc)
    name = item.get("shortName") or item["symbol"]
    return (f"{name} ({item['symbol']})\n"
            f"{price:.2f} {item['currency']}  ·  {category}\n\n"
            f"Yahoo Finance  ·  {date:%d.%m.%Y %H:%M} UTC\n"
            "Данные могут запаздывать.")


def get_card(category: str, text: str) -> str:
    """Запрашивает данные по тикеру на выбранном режиме торгов."""
    code = check_code(text)
    try:
        if category in US_MARKETS:
            url = f"{US_URL}{code}?interval=1d&range=5d"
            request = Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with urlopen(request, timeout=10) as response:
                return format_us(json.load(response), category)
        board = BOARDS[category]
        url = f"{BASE_URL}{board}/securities/{code}.json?iss.meta=off"
        with urlopen(url, timeout=10) as response:
            return format_card(json.load(response), category)
    except HTTPError as error:
        if error.code == 404:
            raise ValueError("Тикер не найден. Проверьте код.") from error
        raise ValueError("Сервис котировок недоступен.") from error
    except (OSError, HTTPException) as error:
        raise ValueError("Биржа недоступна. Повторите позже.") from error
    except (KeyError, IndexError, TypeError, json.JSONDecodeError,
            UnicodeError, OverflowError) as error:
        raise ValueError("Неверный формат ответа биржи.") from error
