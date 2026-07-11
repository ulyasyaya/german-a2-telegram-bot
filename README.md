# German A2 Telegram Bot

Ежедневные уроки немецкого языка для уровня A2 в Telegram.

## Возможности (MVP)

- `/start` — регистрация и приветствие
- `/today` — интерактивный урок: лексика, повторение, чтение, грамматика
- `/progress` — статистика прогресса
- `/help` — справка
- 7 готовых уроков в YAML-формате
- Интервальное повторение слов (SRS)
- SQLite для хранения прогресса

## Быстрый старт

### 1. Создайте бота

1. Откройте [@BotFather](https://t.me/BotFather) в Telegram
2. Отправьте `/newbot` и следуйте инструкциям
3. Скопируйте токен

### 2. Настройте окружение

```bash
cd ~/Documents/german-a2-telegram-bot
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# Отредактируйте .env — вставьте TELEGRAM_BOT_TOKEN
```

### 3. Запустите бота

```bash
python -m bot.main
```

### 4. Протестируйте

Откройте бота в Telegram и отправьте `/start`, затем `/today`.

## Структура проекта

```
bot/           — код бота
content/       — уроки и грамматика (YAML)
tests/         — тесты
data/          — база SQLite (создаётся автоматически)
```

## Тесты

```bash
pytest tests/ -v
```

## Дальнейшие шаги

См. [PLAN.md](PLAN.md) — Фаза 2: планировщик ежедневной рассылки, `/settings`, `/review`.
