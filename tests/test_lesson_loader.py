import os

os.environ.setdefault("TELEGRAM_BOT_TOKEN", "test-token")

from bot.services.lesson_loader import LessonLoader


def test_load_day_001():
    loader = LessonLoader()
    lesson = loader.load_lesson(1)

    assert lesson.day == 1
    assert lesson.title == "Моя семья"
    assert len(lesson.vocabulary) == 6
    assert lesson.grammar is not None
    assert lesson.reading is not None
    assert len(lesson.reading.questions) == 3


def test_get_max_day():
    loader = LessonLoader()
    assert loader.get_max_day() == 7


def test_load_grammar_rule():
    loader = LessonLoader()
    rule = loader.load_grammar_rule("possessivpronomen")

    assert rule.rule_id == "possessivpronomen"
    assert "mein" in rule.explanation
