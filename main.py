"""Справочный Telegram-бот. Запуск: python main.py."""

import asyncio
import os
import sys
from getpass import getpass

from telegram import ReplyKeyboardMarkup, Update
from telegram.error import TelegramError
from telegram.ext import Application, ContextTypes, MessageHandler, filters

from market import BOARDS, get_card
from settings import load_settings, save_settings

EXAMPLES = {"Акции": ["SBER", "TATN"], "Индексы": ["IMOEX", "MOEX10"]}


def answer(user: str, text: str) -> tuple[str, str]:
    """Возвращает ответ и название раздела для клавиатуры."""
    category = "Акции"
    try:
        settings = load_settings()
        category = settings.get(user, category)
        text = text.strip()
        if text in BOARDS:
            settings[user] = text
            save_settings(settings)
            category = text
        elif text not in ("/start", "/help", "Помощь"):
            return get_card(category, text), category
        example = EXAMPLES[category][0]
        message = (f"Раздел «{category}». Выберите кнопку или введите "
                   f"тикер, например {example}.\n"
                   "Бот запомнит выбранный раздел.")
        return message, category
    except ValueError as error:
        return str(error), category


async def reply(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Обрабатывает сообщение и показывает кнопки выбранного раздела."""
    message = update.effective_message
    user = update.effective_user
    if not message or not user:
        return
    if not message.text:
        await message.reply_text("Отправьте тикер текстом или нажмите /help.")
        return
    text, category = await asyncio.to_thread(answer, str(user.id),
                                             message.text)
    keyboard = ReplyKeyboardMarkup(
        [list(BOARDS), EXAMPLES[category], ["Помощь"]], resize_keyboard=True
    )
    await message.reply_text(text, reply_markup=keyboard)


async def show_error(update: object,
                     context: ContextTypes.DEFAULT_TYPE) -> None:
    """Сообщает об ошибке без вывода токена и переписки."""
    print(f"Ошибка обработки сообщения ({type(context.error).__name__}).")


def main() -> None:
    """Запускает получение сообщений из Telegram."""
    token = os.getenv("BOT_TOKEN", "").strip()
    if not token and sys.stdin.isatty():
        try:
            token = getpass("Введите токен от BotFather: ").strip()
        except (KeyboardInterrupt, EOFError):
            return
    if not token:
        print("Задайте токен бота в переменной окружения BOT_TOKEN.")
        return
    try:
        app = Application.builder().token(token).build()
        app.add_handler(MessageHandler(filters.ALL, reply))
        app.add_error_handler(show_error)
        app.run_polling()
    except TelegramError:
        print("Проверьте токен и подключение к Telegram.")


if __name__ == "__main__":
    main()
