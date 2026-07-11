from bot.services.lesson_loader import GrammarRule, Lesson, VocabularyItem


def format_intro(lesson: Lesson) -> str:
    grammar_hint = ""
    if lesson.grammar:
        grammar_hint = f"\n\nСегодня разберём: _{lesson.grammar.title}_"

    return (
        f"📅 *Урок {lesson.day} из {lesson.total_days}*\n"
        f"🎯 *{lesson.title}* ({lesson.title_de})"
        f"{grammar_hint}\n\n"
        "Начнём с новой лексики. Для каждого слова нажмите кнопку ниже."
    )


def format_vocabulary_item(item: VocabularyItem, index: int, total: int) -> str:
    example_ru = f"\n_{item.example_ru}_" if item.example_ru else ""
    return (
        f"📚 *Слово {index + 1}/{total}*\n\n"
        f"*{item.word}* — {item.translation}\n"
        f"_{item.example}_"
        f"{example_ru}"
    )


def format_review_section(
    words: list[VocabularyItem],
    grammar_rule: GrammarRule | None,
) -> str:
    lines = ["🔄 *Повторение*\n"]

    for item in words:
        lines.append(f"• *{item.word}* — {item.translation}")
        lines.append(f"  _{item.example}_\n")

    if grammar_rule:
        lines.append(f"📖 *{grammar_rule.title}*")
        lines.append(grammar_rule.explanation)
        if grammar_rule.example:
            lines.append(f"_{grammar_rule.example}_")

    return "\n".join(lines)


def format_reading_text(lesson: Lesson) -> str:
    if not lesson.reading:
        return ""
    return f"📖 *{lesson.reading.title}*\n\n{lesson.reading.text}"


def format_reading_question(lesson: Lesson, question_index: int) -> str:
    if not lesson.reading:
        return ""
    question = lesson.reading.questions[question_index]
    total = len(lesson.reading.questions)
    return (
        f"❓ *Вопрос {question_index + 1}/{total}*\n\n"
        f"{question.question}"
    )


def format_grammar_section(lesson: Lesson) -> str:
    if not lesson.grammar:
        return ""
    return (
        f"📝 *Грамматика: {lesson.grammar.title}*\n\n"
        f"{lesson.grammar.explanation}\n\n"
        f"*Задание:* {lesson.grammar.exercise.question}"
    )


def format_lesson_summary(
    lesson: Lesson,
    score: int,
    total: int,
    new_words: int,
    reviewed_words: int,
) -> str:
    next_hint = ""
    if lesson.day < lesson.total_days:
        next_hint = f"\n\nЗавтра — урок {lesson.day + 1}. Используйте /today, когда будете готовы."

    return (
        f"✅ *Урок {lesson.day} завершён!*\n\n"
        f"Выучено слов: {new_words} новых + {reviewed_words} повторённых\n"
        f"Правильных ответов: {score}/{total}"
        f"{next_hint}"
    )
