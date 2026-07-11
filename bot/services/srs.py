from datetime import date, timedelta

from sqlalchemy.orm import Session

from bot.db.database import UserGrammar, UserVocabulary

MAX_INTERVAL_DAYS = 30


def review_word(session: Session, user_id: int, word: str, known: bool) -> UserVocabulary:
    entry = (
        session.query(UserVocabulary)
        .filter_by(user_id=user_id, word=word)
        .one_or_none()
    )
    today = date.today()

    if entry is None:
        entry = UserVocabulary(user_id=user_id, word=word)
        session.add(entry)

    if known:
        entry.repetitions += 1
        if entry.repetitions == 1:
            entry.interval_days = 1
        else:
            entry.interval_days = min(
                MAX_INTERVAL_DAYS,
                max(1, int(entry.interval_days * entry.ease_factor)),
            )
        entry.ease_factor = min(3.0, entry.ease_factor + 0.1)
    else:
        entry.repetitions = 0
        entry.interval_days = 1
        entry.ease_factor = max(1.3, entry.ease_factor - 0.2)

    entry.last_review = today
    entry.next_review = today + timedelta(days=entry.interval_days)
    return entry


def add_vocabulary_for_lesson(session: Session, user_id: int, words: list[str]) -> None:
    today = date.today()
    for word in words:
        existing = (
            session.query(UserVocabulary)
            .filter_by(user_id=user_id, word=word)
            .one_or_none()
        )
        if existing is None:
            session.add(
                UserVocabulary(
                    user_id=user_id,
                    word=word,
                    next_review=today + timedelta(days=1),
                )
            )


def get_due_vocabulary(session: Session, user_id: int, limit: int = 3) -> list[str]:
    today = date.today()
    entries = (
        session.query(UserVocabulary)
        .filter(UserVocabulary.user_id == user_id)
        .filter(UserVocabulary.next_review <= today)
        .order_by(UserVocabulary.next_review.asc())
        .limit(limit)
        .all()
    )
    return [entry.word for entry in entries]


def review_grammar(session: Session, user_id: int, rule_id: str, known: bool) -> UserGrammar:
    entry = (
        session.query(UserGrammar)
        .filter_by(user_id=user_id, rule_id=rule_id)
        .one_or_none()
    )
    today = date.today()

    if entry is None:
        entry = UserGrammar(user_id=user_id, rule_id=rule_id)
        session.add(entry)

    if known:
        entry.interval_days = min(
            MAX_INTERVAL_DAYS,
            max(3, int(entry.interval_days * entry.ease_factor)),
        )
        entry.ease_factor = min(3.0, entry.ease_factor + 0.1)
    else:
        entry.interval_days = 3
        entry.ease_factor = max(1.3, entry.ease_factor - 0.2)

    entry.last_review = today
    entry.next_review = today + timedelta(days=entry.interval_days)
    return entry


def add_grammar_rule(session: Session, user_id: int, rule_id: str) -> None:
    existing = (
        session.query(UserGrammar)
        .filter_by(user_id=user_id, rule_id=rule_id)
        .one_or_none()
    )
    if existing is None:
        session.add(
            UserGrammar(
                user_id=user_id,
                rule_id=rule_id,
                next_review=date.today() + timedelta(days=3),
            )
        )


def get_due_grammar(session: Session, user_id: int, limit: int = 1) -> list[str]:
    today = date.today()
    entries = (
        session.query(UserGrammar)
        .filter(UserGrammar.user_id == user_id)
        .filter(UserGrammar.next_review <= today)
        .order_by(UserGrammar.next_review.asc())
        .limit(limit)
        .all()
    )
    return [entry.rule_id for entry in entries]
