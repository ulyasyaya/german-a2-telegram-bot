from telegram import Update
from telegram.ext import ContextTypes

from bot.db.database import SessionLocal
from bot.services.users import get_or_create_user


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if update.message is None:
        return

    await update.message.reply_text(
        "ℹ️ *Справка*\n\n"
        "Бот присылает ежедневные уроки немецкого для уровня A2.\n"
        "Каждый урок включает:\n"
        "• новую лексику\n"
        "• повторение прошлых слов и правил\n"
        "• текст для чтения с вопросами\n"
        "• грамматическое упражнение\n\n"
        "*Команды:*\n"
        "/start — регистрация и приветствие\n"
        "/today — начать или продолжить урок\n"
        "/progress — ваш прогресс\n"
        "/help — эта справка",
        parse_mode="Markdown",
    )


async def progress_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if update.effective_user is None or update.message is None:
        return

    from bot.db.database import LessonProgress

    with SessionLocal() as session:
        user = get_or_create_user(
            session,
            telegram_id=update.effective_user.id,
            username=update.effective_user.username,
        )
        completed = (
            session.query(LessonProgress)
            .filter_by(user_id=user.id, completed=True)
            .count()
        )
        total_score = (
            session.query(LessonProgress)
            .filter_by(user_id=user.id, completed=True)
            .all()
        )
        correct = sum(item.score or 0 for item in total_score)
        questions = sum(item.total or 0 for item in total_score)
        accuracy = f"{round(correct / questions * 100)}%" if questions else "—"

    await update.message.reply_text(
        "📊 *Ваш прогресс*\n\n"
        f"Текущий урок: *{user.current_day}*\n"
        f"Завершено уроков: *{completed}*\n"
        f"Точность ответов: *{accuracy}*",
        parse_mode="Markdown",
    )
