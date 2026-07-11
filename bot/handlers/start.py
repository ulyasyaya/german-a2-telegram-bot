from telegram import Update
from telegram.ext import ContextTypes

from bot.db.database import SessionLocal
from bot.services.users import get_or_create_user


async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if update.effective_user is None or update.message is None:
        return

    with SessionLocal() as session:
        user = get_or_create_user(
            session,
            telegram_id=update.effective_user.id,
            username=update.effective_user.username,
        )

    await update.message.reply_text(
        "👋 *Willkommen!* Добро пожаловать в бот для изучения немецкого (уровень A2).\n\n"
        f"Ваш текущий урок: *{user.current_day}*\n"
        f"Время урока по умолчанию: {user.lesson_time} ({user.timezone})\n\n"
        "*Команды:*\n"
        "/today — получить сегодняшний урок\n"
        "/progress — статистика\n"
        "/help — справка\n\n"
        "Нажмите /today, чтобы начать!",
        parse_mode="Markdown",
    )
