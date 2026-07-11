import os
from datetime import date, timedelta

os.environ.setdefault("TELEGRAM_BOT_TOKEN", "test-token")

from bot.db.database import SessionLocal, User, UserVocabulary, init_db
from bot.services.srs import add_vocabulary_for_lesson, get_due_vocabulary, review_word


def test_srs_interval_increases_on_known():
    init_db()

    with SessionLocal() as session:
        user = User(telegram_id=999001, username="test")
        session.add(user)
        session.commit()
        session.refresh(user)

        add_vocabulary_for_lesson(session, user.id, ["das Haus"])
        review_word(session, user.id, "das Haus", known=True)
        session.commit()

        entry = session.query(UserVocabulary).filter_by(user_id=user.id, word="das Haus").one()
        assert entry.repetitions == 1
        assert entry.interval_days >= 1


def test_due_vocabulary():
    init_db()

    with SessionLocal() as session:
        user = User(telegram_id=999002, username="test2")
        session.add(user)
        session.commit()
        session.refresh(user)

        session.add(
            UserVocabulary(
                user_id=user.id,
                word="der Test",
                next_review=date.today() - timedelta(days=1),
            )
        )
        session.commit()

        due = get_due_vocabulary(session, user.id)
        assert "der Test" in due
