import structlog
from telegram.ext import Application, CallbackQueryHandler, CommandHandler

from bot.config import settings
from bot.db.database import init_db
from bot.handlers.help import help_command, progress_command
from bot.handlers.lesson import lesson_callback, today_command
from bot.handlers.start import start_command

logger = structlog.get_logger()


def create_application() -> Application:
    init_db()

    application = (
        Application.builder()
        .token(settings.telegram_bot_token)
        .build()
    )

    application.add_handler(CommandHandler("start", start_command))
    application.add_handler(CommandHandler("today", today_command))
    application.add_handler(CommandHandler("help", help_command))
    application.add_handler(CommandHandler("progress", progress_command))
    application.add_handler(CallbackQueryHandler(lesson_callback))

    return application


def main() -> None:
    structlog.configure(
        processors=[
            structlog.processors.add_log_level,
            structlog.processors.TimeStamper(fmt="iso"),
            structlog.dev.ConsoleRenderer(),
        ],
    )
    logger.info("starting_bot")
    application = create_application()
    application.run_polling(allowed_updates=["message", "callback_query"])


if __name__ == "__main__":
    main()
