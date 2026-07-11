from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum

from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.ext import ContextTypes

from bot.db.database import SessionLocal
from bot.services.lesson_engine import (
    format_grammar_section,
    format_intro,
    format_lesson_summary,
    format_reading_question,
    format_reading_text,
    format_review_section,
    format_vocabulary_item,
)
from bot.services.lesson_loader import Lesson, LessonLoader, VocabularyItem
from bot.services.srs import (
    add_grammar_rule,
    add_vocabulary_for_lesson,
    get_due_grammar,
    get_due_vocabulary,
    review_grammar,
    review_word,
)
from bot.services.users import complete_lesson, get_or_create_user, is_lesson_completed

loader = LessonLoader()


class Stage(str, Enum):
    INTRO = "intro"
    VOCAB = "vocab"
    REVIEW = "review"
    READING_TEXT = "reading_text"
    READING_Q = "reading_q"
    GRAMMAR = "grammar"
    DONE = "done"


@dataclass
class LessonState:
    day: int
    stage: Stage = Stage.INTRO
    vocab_index: int = 0
    reading_q_index: int = 0
    score: int = 0
    total: int = 0
    new_words: int = 0
    reviewed_words: int = 0
    review_words: list[VocabularyItem] = field(default_factory=list)
    review_grammar_id: str | None = None


def _state_key(user_id: int) -> str:
    return f"lesson_{user_id}"


def _get_state(context: ContextTypes.DEFAULT_TYPE, user_id: int) -> LessonState | None:
    raw = context.user_data.get(_state_key(user_id))
    if raw is None:
        return None
    return LessonState(
        day=raw["day"],
        stage=Stage(raw["stage"]),
        vocab_index=raw["vocab_index"],
        reading_q_index=raw["reading_q_index"],
        score=raw["score"],
        total=raw["total"],
        new_words=raw["new_words"],
        reviewed_words=raw["reviewed_words"],
        review_words=[
            VocabularyItem(
                word=item["word"],
                translation=item["translation"],
                example=item["example"],
                example_ru=item.get("example_ru", ""),
            )
            for item in raw.get("review_words", [])
        ],
        review_grammar_id=raw.get("review_grammar_id"),
    )


def _set_state(context: ContextTypes.DEFAULT_TYPE, user_id: int, state: LessonState) -> None:
    context.user_data[_state_key(user_id)] = {
        "day": state.day,
        "stage": state.stage.value,
        "vocab_index": state.vocab_index,
        "reading_q_index": state.reading_q_index,
        "score": state.score,
        "total": state.total,
        "new_words": state.new_words,
        "reviewed_words": state.reviewed_words,
        "review_words": [
            {
                "word": item.word,
                "translation": item.translation,
                "example": item.example,
                "example_ru": item.example_ru,
            }
            for item in state.review_words
        ],
        "review_grammar_id": state.review_grammar_id,
    }


def _clear_state(context: ContextTypes.DEFAULT_TYPE, user_id: int) -> None:
    context.user_data.pop(_state_key(user_id), None)


def _vocab_keyboard(day: int, index: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        [
            [
                InlineKeyboardButton("✅ Знаю", callback_data=f"v:{day}:{index}:k"),
                InlineKeyboardButton("❓ Позже", callback_data=f"v:{day}:{index}:l"),
            ]
        ]
    )


def _options_keyboard(prefix: str, day: int, question_index: int, options: list[str]) -> InlineKeyboardMarkup:
    buttons = [
        [InlineKeyboardButton(text, callback_data=f"{prefix}:{day}:{question_index}:{idx}")]
        for idx, text in enumerate(options)
    ]
    return InlineKeyboardMarkup(buttons)


async def today_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if update.effective_user is None or update.message is None:
        return

    user_id = update.effective_user.id

    with SessionLocal() as session:
        user = get_or_create_user(
            session,
            telegram_id=user_id,
            username=update.effective_user.username,
        )
        day = user.current_day
        max_day = loader.get_max_day()

        if day > max_day:
            await update.message.reply_text(
                "🎉 Вы прошли все доступные уроки! Скоро добавим новые.",
            )
            return

        if is_lesson_completed(session, user.id, day):
            await update.message.reply_text(
                f"✅ Урок {day} уже завершён. Следующий урок: *{day + 1}*.\n"
                "Используйте /today для следующего урока, когда будете готовы.",
                parse_mode="Markdown",
            )
            if day < max_day:
                user.current_day = day + 1
                session.commit()
            return

    if _get_state(context, user_id) is not None:
        await update.message.reply_text(
            "У вас уже есть активный урок. Продолжайте нажимать кнопки в сообщениях выше "
            "или дождитесь завершения.",
        )
        return

    try:
        lesson = loader.load_lesson(day)
    except FileNotFoundError:
        await update.message.reply_text(f"Урок {day} пока не готов. Попробуйте позже.")
        return

    state = LessonState(day=day, new_words=len(lesson.vocabulary))
    _set_state(context, user_id, state)

    await update.message.reply_text(format_intro(lesson), parse_mode="Markdown")
    await _send_vocabulary(update, context, lesson, state)


async def _send_vocabulary(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE,
    lesson: Lesson,
    state: LessonState,
) -> None:
    if update.effective_chat is None:
        return

    if state.vocab_index >= len(lesson.vocabulary):
        await _send_review(update, context, lesson, state)
        return

    item = lesson.vocabulary[state.vocab_index]
    state.stage = Stage.VOCAB
    _set_state(context, update.effective_user.id, state)

    await context.bot.send_message(
        chat_id=update.effective_chat.id,
        text=format_vocabulary_item(item, state.vocab_index, len(lesson.vocabulary)),
        reply_markup=_vocab_keyboard(lesson.day, state.vocab_index),
        parse_mode="Markdown",
    )


async def _send_review(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE,
    lesson: Lesson,
    state: LessonState,
) -> None:
    if update.effective_user is None or update.effective_chat is None:
        return

    review_words: list[VocabularyItem] = []
    grammar_rule = None

    with SessionLocal() as session:
        user = get_or_create_user(
            session,
            telegram_id=update.effective_user.id,
            username=update.effective_user.username,
        )
        due_words = get_due_vocabulary(session, user.id, limit=3)
        for word in due_words:
            for past_day in range(1, lesson.day):
                try:
                    for item in loader.load_vocabulary_from_day(past_day):
                        if item.word == word:
                            review_words.append(item)
                            break
                except FileNotFoundError:
                    continue

        due_grammar = get_due_grammar(session, user.id, limit=1)
        state.review_grammar_id = due_grammar[0] if due_grammar else None
        state.reviewed_words = len(review_words)
        state.stage = Stage.REVIEW
        _set_state(context, update.effective_user.id, state)

    if state.review_grammar_id:
        try:
            grammar_rule = loader.load_grammar_rule(state.review_grammar_id)
        except FileNotFoundError:
            grammar_rule = None

    state.review_words = review_words

    if review_words or grammar_rule:
        await context.bot.send_message(
            chat_id=update.effective_chat.id,
            text=format_review_section(review_words, grammar_rule),
            parse_mode="Markdown",
        )

    await _send_reading_text(update, context, lesson, state)


async def _send_reading_text(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE,
    lesson: Lesson,
    state: LessonState,
) -> None:
    if update.effective_chat is None:
        return

    if not lesson.reading:
        await _send_grammar(update, context, lesson, state)
        return

    state.stage = Stage.READING_TEXT
    _set_state(context, update.effective_user.id, state)

    await context.bot.send_message(
        chat_id=update.effective_chat.id,
        text=format_reading_text(lesson),
        parse_mode="Markdown",
    )
    await _send_reading_question(update, context, lesson, state)


async def _send_reading_question(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE,
    lesson: Lesson,
    state: LessonState,
) -> None:
    if update.effective_chat is None or not lesson.reading:
        return

    if state.reading_q_index >= len(lesson.reading.questions):
        await _send_grammar(update, context, lesson, state)
        return

    state.stage = Stage.READING_Q
    _set_state(context, update.effective_user.id, state)

    question = lesson.reading.questions[state.reading_q_index]
    await context.bot.send_message(
        chat_id=update.effective_chat.id,
        text=format_reading_question(lesson, state.reading_q_index),
        reply_markup=_options_keyboard(
            "rq",
            lesson.day,
            state.reading_q_index,
            question.options,
        ),
        parse_mode="Markdown",
    )


async def _send_grammar(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE,
    lesson: Lesson,
    state: LessonState,
) -> None:
    if update.effective_chat is None:
        return

    if not lesson.grammar:
        await _finish_lesson(update, context, lesson, state)
        return

    state.stage = Stage.GRAMMAR
    _set_state(context, update.effective_user.id, state)

    await context.bot.send_message(
        chat_id=update.effective_chat.id,
        text=format_grammar_section(lesson),
        reply_markup=_options_keyboard(
            "gq",
            lesson.day,
            0,
            lesson.grammar.exercise.options,
        ),
        parse_mode="Markdown",
    )


async def _finish_lesson(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE,
    lesson: Lesson,
    state: LessonState,
) -> None:
    if update.effective_user is None or update.effective_chat is None:
        return

    with SessionLocal() as session:
        user = get_or_create_user(
            session,
            telegram_id=update.effective_user.id,
            username=update.effective_user.username,
        )
        add_vocabulary_for_lesson(
            session,
            user.id,
            [item.word for item in lesson.vocabulary],
        )
        if lesson.grammar:
            add_grammar_rule(session, user.id, lesson.grammar.rule_id)
        complete_lesson(session, user, lesson.day, state.score, state.total)

    state.stage = Stage.DONE
    _clear_state(context, update.effective_user.id)

    await context.bot.send_message(
        chat_id=update.effective_chat.id,
        text=format_lesson_summary(
            lesson,
            state.score,
            state.total,
            state.new_words,
            state.reviewed_words,
        ),
        parse_mode="Markdown",
    )


async def lesson_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    if query is None or query.data is None or update.effective_user is None:
        return

    await query.answer()
    user_id = update.effective_user.id
    state = _get_state(context, user_id)
    if state is None:
        await query.edit_message_reply_markup(reply_markup=None)
        await query.message.reply_text("Сессия урока истекла. Начните заново: /today")
        return

    parts = query.data.split(":")
    action = parts[0]

    try:
        lesson = loader.load_lesson(state.day)
    except FileNotFoundError:
        await query.message.reply_text("Урок не найден.")
        return

    if action == "v":
        _, day_str, index_str, choice = parts
        if int(day_str) != state.day or int(index_str) != state.vocab_index:
            return

        item = lesson.vocabulary[state.vocab_index]
        known = choice == "k"

        with SessionLocal() as session:
            user = get_or_create_user(
                session,
                telegram_id=user_id,
                username=update.effective_user.username,
            )
            review_word(session, user.id, item.word, known)
            session.commit()

        await query.edit_message_reply_markup(reply_markup=None)
        label = "✅ Знаю" if known else "❓ Повторю позже"
        await query.message.reply_text(f"{item.word} — {label}")

        state.vocab_index += 1
        _set_state(context, user_id, state)
        await _send_vocabulary(update, context, lesson, state)
        return

    if action == "rq":
        _, day_str, q_index_str, option_str = parts
        if int(day_str) != state.day or int(q_index_str) != state.reading_q_index:
            return

        question = lesson.reading.questions[state.reading_q_index] if lesson.reading else None
        if question is None:
            return

        chosen = int(option_str)
        correct = chosen == question.correct_index
        state.total += 1
        if correct:
            state.score += 1

        await query.edit_message_reply_markup(reply_markup=None)
        if correct:
            await query.message.reply_text("✅ Верно!")
        else:
            correct_answer = question.options[question.correct_index]
            await query.message.reply_text(
                f"❌ Неверно. Правильный ответ: *{correct_answer}*\n\n_{question.explanation}_",
                parse_mode="Markdown",
            )

        state.reading_q_index += 1
        _set_state(context, user_id, state)
        await _send_reading_question(update, context, lesson, state)
        return

    if action == "gq":
        _, day_str, _, option_str = parts
        if int(day_str) != state.day or not lesson.grammar:
            return

        chosen = int(option_str)
        exercise = lesson.grammar.exercise
        correct = chosen == exercise.correct_index
        state.total += 1
        if correct:
            state.score += 1

        with SessionLocal() as session:
            user = get_or_create_user(
                session,
                telegram_id=user_id,
                username=update.effective_user.username,
            )
            review_grammar(session, user.id, lesson.grammar.rule_id, correct)
            session.commit()

        await query.edit_message_reply_markup(reply_markup=None)
        if correct:
            await query.message.reply_text(f"✅ Верно!\n\n_{exercise.explanation}_", parse_mode="Markdown")
        else:
            correct_answer = exercise.options[exercise.correct_index]
            await query.message.reply_text(
                f"❌ Неверно. Правильный ответ: *{correct_answer}*\n\n_{exercise.explanation}_",
                parse_mode="Markdown",
            )

        await _finish_lesson(update, context, lesson, state)
