from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    telegram_bot_token: str
    database_url: str = "sqlite:///data/bot.db"
    default_timezone: str = "Europe/Moscow"
    default_lesson_time: str = "09:00"
    content_dir: str = "content"

    @property
    def content_path(self) -> Path:
        return Path(self.content_dir)


settings = Settings()
