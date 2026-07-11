from __future__ import annotations

import asyncio
import os
import html
import re
from datetime import date, datetime
from zoneinfo import ZoneInfo

from telegram import Bot

from bot.services.lesson_engine import (
    format_grammar_section,
    format_intro,
    format_reading_question,
    format_reading_text,
    format_vocabulary_item,
)
from bot.services.lesson_loader import LessonLoader


TELEGRAM_MESSAGE_LIMIT = 4000


def split_message(text: str, limit: int = TELEGRAM_MESSAGE_LIMIT) -> list[str]:
    """Делит длинный урок на несколько сообщений Telegram."""
    if len(text) <= limit:
        return [text]

    parts: list[str] = []
    current = ""

    for paragraph in text.split("\n\n"):
        candidate = f"{current}\n\n{paragraph}".strip()

        if len(candidate) <= limit:
            current = candidate
            continue

        if current:
            parts.append(current)

        while len(paragraph) > limit:
            parts.append(paragraph[:limit])
            paragraph = paragraph[limit:]

        current = paragraph

    if current:
        parts.append(current)

    return parts


def get_daily_lesson():
    loader = LessonLoader()
    max_day = loader.get_max_day()

    if max_day < 1:
        raise RuntimeError("В проекте не найдено ни одного урока.")

    moscow_today = datetime.now(ZoneInfo("Europe/Moscow")).date()
    start_date = date(2026, 7, 11)

    days_since_start = (moscow_today - start_date).days
    lesson_day = (days_since_start % max_day) + 1

    return loader.load_lesson(lesson_day)


def build_messages() -> list[str]:
    lesson = get_daily_lesson()
    messages: list[str] = [format_intro(lesson)]
    answers: list[str] = []

    for index, item in enumerate(lesson.vocabulary):
        messages.append(
            format_vocabulary_item(
                item,
                index,
                len(lesson.vocabulary),
            )
        )

    if lesson.reading:
        messages.append(format_reading_text(lesson))

        for index, question in enumerate(lesson.reading.questions):
            question_text = format_reading_question(lesson, index)

            options = "\n".join(
                f"{number}. {option}"
                for number, option in enumerate(question.options, start=1)
            )

            messages.append(
                f"{question_text}\n\n"
                f"{options}\n\n"
                "_Сначала выбери ответ самостоятельно._"
            )

            correct_answer = question.options[question.correct_index]
            answers.append(
                f"*Чтение, вопрос {index + 1}:* {correct_answer}\n"
                f"_{question.explanation}_"
            )

    if lesson.grammar:
        messages.append(format_grammar_section(lesson))

        exercise = lesson.grammar.exercise
        options = "\n".join(
            f"{number}. {option}"
            for number, option in enumerate(exercise.options, start=1)
        )

        messages.append(
            f"*Задание по грамматике*\n\n"
            f"{options}\n\n"
            "_Сначала выбери ответ самостоятельно._"
        )

        correct_answer = exercise.options[exercise.correct_index]
        answers.append(
            f"*Грамматика:* {correct_answer}\n"
            f"_{exercise.explanation}_"
        )

    if answers:
        messages.append(
            "✅ *Ответы для проверки*\n\n"
            + "\n\n".join(answers)
        )

    messages.append(
        "Готово на сегодня 🇩🇪\n"
        "До следующего урока!"
    )

    return messages
def markdown_to_html(text: str) -> str:
    """Безопасно преобразует простое форматирование в HTML для Telegram."""
    escaped = html.escape(text)

    # **жирный**
    escaped = re.sub(
        r"\*\*([^*\n]+)\*\*",
        r"<b>\1</b>",
        escaped,
    )

    # *жирный*
    escaped = re.sub(
        r"\*([^*\n]+)\*",
        r"<b>\1</b>",
        escaped,
    )

    # _курсив_
    escaped = re.sub(
        r"_([^_\n]+)_",
        r"<i>\1</i>",
        escaped,
    )

    return escaped

async def send_daily_lesson() -> None:
    token = os.environ.get("TELEGRAM_BOT_TOKEN")
    chat_id = os.environ.get("TELEGRAM_CHAT_ID")

    if not token:
        raise RuntimeError("Не задан TELEGRAM_BOT_TOKEN.")

    if not chat_id:
        raise RuntimeError("Не задан TELEGRAM_CHAT_ID.")

    bot = Bot(token=token)

    for message in build_messages():
        for part in split_message(message):
            await bot.send_message(
    chat_id=chat_id,
    text=markdown_to_html(part),
    parse_mode="HTML",
)
            await asyncio.sleep(0.5)


if __name__ == "__main__":
    asyncio.run(send_daily_lesson())
