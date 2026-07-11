from datetime import datetime, timezone

from sqlalchemy.orm import Session

from bot.config import settings
from bot.db.database import LessonProgress, User


def get_or_create_user(session: Session, telegram_id: int, username: str | None) -> User:
    user = session.query(User).filter_by(telegram_id=telegram_id).one_or_none()
    if user is None:
        user = User(
            telegram_id=telegram_id,
            username=username,
            timezone=settings.default_timezone,
            lesson_time=settings.default_lesson_time,
        )
        session.add(user)
        session.commit()
        session.refresh(user)
    elif username and user.username != username:
        user.username = username
        session.commit()
    return user


def is_lesson_completed(session: Session, user_id: int, day: int) -> bool:
    progress = (
        session.query(LessonProgress)
        .filter_by(user_id=user_id, day=day, completed=True)
        .one_or_none()
    )
    return progress is not None


def complete_lesson(
    session: Session,
    user: User,
    day: int,
    score: int,
    total: int,
) -> None:
    progress = (
        session.query(LessonProgress)
        .filter_by(user_id=user.id, day=day)
        .one_or_none()
    )
    if progress is None:
        progress = LessonProgress(user_id=user.id, day=day)
        session.add(progress)

    progress.completed = True
    progress.score = score
    progress.total = total
    progress.completed_at = progress.completed_at or datetime.now(timezone.utc)

    if day >= user.current_day:
        user.current_day = day + 1

    session.commit()
