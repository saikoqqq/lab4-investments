"""Проверка запросов, настроек и диалога без токена Telegram."""

import json
import unittest
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import AsyncMock, Mock, patch

from main import answer, reply
from market import check_code, format_card, format_us, get_card
from settings import load_settings, save_settings


class MarketTest(unittest.TestCase):
    """Проверяет разбор ответа биржи."""

    def setUp(self) -> None:
        """Создаёт две таблицы в формате ISS."""
        self.data = {
            "securities": {
                "columns": ["SHORTNAME", "SECID", "LOTSIZE"],
                "data": [["Сбербанк", "SBER", 10]]
            },
            "marketdata": {
                "columns": ["SYSTIME", "LAST", "CURRENTVALUE"],
                "data": [["2025-01-03 14:00:00", 280.5, 3100]]
            }
        }

    def test_code(self) -> None:
        """Проверяет регистр, пробелы и границы длины."""
        for code in ["a", " ab ", "MOEX10", "x" * 12]:
            self.assertEqual(check_code(code), code.strip().upper())
        for code in ["", "я", "СБЕР", "a/b", "x" * 13]:
            with self.assertRaises(ValueError):
                check_code(code)

    def test_share(self) -> None:
        """Проверяет запрос акции и вывод размера лота."""
        body = json.dumps(self.data).encode()
        with patch("market.urlopen", return_value=BytesIO(body)) as request:
            card = get_card("Акции", "sber")
            self.assertIn("TQBR/securities/SBER", request.call_args.args[0])
            self.assertIn("280.50 руб.", card)
            self.assertIn("10 шт.", card)

    def test_index(self) -> None:
        """Проверяет выбор текущего значения индекса."""
        self.data["securities"]["data"] = [["Индекс", "IMOEX", None]]
        card = format_card(self.data, "Индексы")
        self.assertIn("3100.00 п.", card)
        self.assertNotIn("лот", card)

    def test_us(self) -> None:
        """Проверяет цену, биржу и тип инструмента."""
        item = {"exchangeName": "NMS", "symbol": "AAPL",
                "instrumentType": "EQUITY", "currency": "USD",
                "regularMarketPrice": 210, "regularMarketTime": 1700000000}
        data = {"chart": {"result": [{"meta": item}]}}
        self.assertIn("210.00 USD", format_us(data, "Nasdaq"))
        with self.assertRaisesRegex(ValueError, "Смените"):
            format_us(data, "NYSE")
        item["exchangeName"] = "NYQ"
        self.assertIn("NYSE", format_us(data, "NYSE"))
        item["instrumentType"] = "ETF"
        with self.assertRaises(ValueError):
            format_us(data, "NYSE")

    def test_empty(self) -> None:
        """Различает отсутствие цены и неизвестный код."""
        self.data["marketdata"]["data"][0][1] = None
        self.assertIn("недоступно", format_card(self.data, "Акции"))
        self.data["marketdata"]["data"] = []
        self.assertIn("котировку", format_card(self.data, "Акции"))
        self.data["securities"]["data"] = []
        with self.assertRaisesRegex(ValueError, "не найден"):
            format_card(self.data, "Акции")

    def test_network(self) -> None:
        """Проверяет тайм-аут и повреждённые ответы."""
        with patch("market.urlopen", side_effect=TimeoutError):
            with self.assertRaisesRegex(ValueError, "недоступна"):
                get_card("Акции", "SBER")
        for body in [b"{}", b"bad", b"[]"]:
            with patch("market.urlopen", return_value=BytesIO(body)):
                with self.assertRaisesRegex(ValueError, "формат"):
                    get_card("Акции", "SBER")


class SettingsTest(unittest.TestCase):
    """Проверяет работу с временным файлом."""

    def test_file(self) -> None:
        """Проверяет создание и повторное чтение настроек."""
        with TemporaryDirectory() as folder:
            path = Path(folder) / "settings.json"
            self.assertEqual(load_settings(path), {})
            save_settings({"1": "Индексы"}, path)
            self.assertEqual(load_settings(path), {"1": "Индексы"})
            for text in ["{", "[]", '{"1": "Книги"}']:
                path.write_text(text, encoding="utf-8")
                with self.assertRaises(ValueError):
                    load_settings(path)
            with self.assertRaises(ValueError):
                save_settings({}, path / "bad.json")

    def test_users(self) -> None:
        """Проверяет независимость выбора двух пользователей."""
        data = {}
        with patch("main.load_settings", return_value=data):
            with patch("main.save_settings") as save:
                answer("1", "✓ Мосбиржа · Индексы")
                save.assert_called_once_with({"1": "Индексы"})
                self.assertEqual(answer("1", "/start")[1], "Индексы")
                self.assertEqual(answer("2", "/help")[1], "Акции")
                self.assertIn("Введите", answer("1", "???")[0])


class DialogTest(unittest.IsolatedAsyncioTestCase):
    """Проверяет отправку сообщений обработчиком Telegram."""

    async def test_keyboard(self) -> None:
        """Проверяет кнопки индексов и реакцию на вложение."""
        update = Mock()
        message = update.effective_message
        message.reply_text = AsyncMock()
        message.text = "/start"
        update.effective_user.id = 42
        with patch("main.load_settings", return_value={"42": "Индексы"}):
            await reply(update, Mock())
        keyboard = message.reply_text.call_args.kwargs["reply_markup"]
        self.assertEqual(keyboard.keyboard[2][0].text, "IMOEX")
        message.text = None
        await reply(update, Mock())
        self.assertIn("текстом", message.reply_text.call_args.args[0])
