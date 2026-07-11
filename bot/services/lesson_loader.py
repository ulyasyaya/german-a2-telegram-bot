from dataclasses import dataclass, field
from datetime import date, timedelta
from pathlib import Path

import yaml

from bot.config import settings


@dataclass
class VocabularyItem:
    word: str
    translation: str
    example: str
    example_ru: str = ""


@dataclass
class GrammarExercise:
    question: str
    options: list[str]
    correct_index: int
    explanation: str


@dataclass
class GrammarBlock:
    rule_id: str
    title: str
    explanation: str
    exercise: GrammarExercise


@dataclass
class ReadingQuestion:
    question: str
    options: list[str]
    correct_index: int
    explanation: str


@dataclass
class ReadingBlock:
    title: str
    text: str
    questions: list[ReadingQuestion]


@dataclass
class Lesson:
    day: int
    title: str
    title_de: str
    block: int
    week: int
    total_days: int = 90
    vocabulary: list[VocabularyItem] = field(default_factory=list)
    grammar: GrammarBlock | None = None
    reading: ReadingBlock | None = None
    review_grammar_ids: list[str] = field(default_factory=list)
    review_vocabulary_from_days: list[int] = field(default_factory=list)


@dataclass
class GrammarRule:
    rule_id: str
    title: str
    explanation: str
    example: str = ""


class LessonLoader:
    def __init__(self, content_dir: Path | None = None) -> None:
        self.content_dir = content_dir or settings.content_path

    def load_lesson(self, day: int) -> Lesson:
        path = self.content_dir / "lessons" / f"day_{day:03d}.yaml"
        if not path.exists():
            raise FileNotFoundError(f"Lesson not found: day {day}")

        with path.open(encoding="utf-8") as file:
            data = yaml.safe_load(file)

        vocabulary = [
            VocabularyItem(
                word=item["word"],
                translation=item["translation"],
                example=item["example"],
                example_ru=item.get("example_ru", ""),
            )
            for item in data.get("vocabulary", [])
        ]

        grammar_data = data.get("grammar")
        grammar = None
        if grammar_data:
            options = grammar_data["exercise"]["options"]
            grammar = GrammarBlock(
                rule_id=grammar_data["rule_id"],
                title=grammar_data["title"],
                explanation=grammar_data["explanation"].strip(),
                exercise=GrammarExercise(
                    question=grammar_data["exercise"]["question"],
                    options=[opt["text"] for opt in options],
                    correct_index=next(
                        index for index, opt in enumerate(options) if opt["correct"]
                    ),
                    explanation=grammar_data["exercise"]["explanation"],
                ),
            )

        reading_data = data.get("reading")
        reading = None
        if reading_data:
            questions = []
            for question in reading_data.get("questions", []):
                options = question["options"]
                questions.append(
                    ReadingQuestion(
                        question=question["question"],
                        options=[opt["text"] for opt in options],
                        correct_index=next(
                            index for index, opt in enumerate(options) if opt["correct"]
                        ),
                        explanation=question["explanation"],
                    )
                )
            reading = ReadingBlock(
                title=reading_data["title"],
                text=reading_data["text"].strip(),
                questions=questions,
            )

        return Lesson(
            day=data["day"],
            title=data["title"],
            title_de=data["title_de"],
            block=data["block"],
            week=data["week"],
            total_days=data.get("total_days", 90),
            vocabulary=vocabulary,
            grammar=grammar,
            reading=reading,
            review_grammar_ids=data.get("review_grammar_ids", []),
            review_vocabulary_from_days=data.get("review_vocabulary_from_days", []),
        )

    def load_grammar_rule(self, rule_id: str) -> GrammarRule:
        path = self.content_dir / "grammar" / f"{rule_id}.yaml"
        if not path.exists():
            raise FileNotFoundError(f"Grammar rule not found: {rule_id}")

        with path.open(encoding="utf-8") as file:
            data = yaml.safe_load(file)

        return GrammarRule(
            rule_id=data["rule_id"],
            title=data["title"],
            explanation=data["explanation"].strip(),
            example=data.get("example", ""),
        )

    def get_max_day(self) -> int:
        lessons_dir = self.content_dir / "lessons"
        days = []
        for path in lessons_dir.glob("day_*.yaml"):
            days.append(int(path.stem.split("_")[1]))
        return max(days) if days else 0

    def load_vocabulary_from_day(self, day: int) -> list[VocabularyItem]:
        return self.load_lesson(day).vocabulary
