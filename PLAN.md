# PLAN: Telegram-бот для изучения немецкого (уровень A2)

## 1. Цель проекта

Создать Telegram-бот, который **ежедневно** отправляет структурированные обучающие и практические уроки немецкого языка для уровня **A2** (CEFR — «элементарный»).

Каждый урок должен включать:
- **Новую лексику и фразы** — 5–8 слов/выражений с переводом и примерами
- **Повторение** — правила и слова из предыдущих уроков (интервальное повторение)
- **Задание на чтение** — короткий текст с вопросами на понимание
- **Задание на грамматику** — упражнение с проверкой ответа

---

## 2. Целевая аудитория

| Параметр | Значение |
|----------|----------|
| Уровень | A2 (после A1, перед B1) |
| Язык объяснений | Русский |
| Формат | Ежедневный урок ~10–15 минут |
| Платформа | Telegram (личные сообщения) |

### Что должен знать пользователь на A2

- Базовые времена: Präsens, Perfekt, Präteritum (sein/haben), Futur I
- Модальные глаголы, Akkusativ/Dativ, предлоги с падежами
- Сравнительная и превосходная степень прилагательных
- Konjunktiv II (würde, könnte — базово)
- Словарный запас ~1200–1500 слов

---

## 3. Архитектура

```
┌─────────────────────────────────────────────────────────┐
│                    Telegram Bot API                      │
└────────────────────────┬────────────────────────────────┘
                         │
┌────────────────────────▼────────────────────────────────┐
│                   Bot Application                        │
│  ┌──────────┐  ┌──────────────┐  ┌───────────────────┐  │
│  │ Handlers │  │   Scheduler  │  │  Lesson Engine    │  │
│  │ /start   │  │  (cron/APScheduler) │  (сборка урока)│  │
│  │ /today   │  └──────────────┘  └───────────────────┘  │
│  │ /review  │                                            │
│  └──────────┘                                            │
└────────────────────────┬────────────────────────────────┘
                         │
┌────────────────────────▼────────────────────────────────┐
│                    SQLite / PostgreSQL                   │
│  users │ progress │ vocabulary │ grammar_rules │ lessons  │
└─────────────────────────────────────────────────────────┘
                         │
┌────────────────────────▼────────────────────────────────┐
│              Контент (JSON/YAML файлы)                   │
│  curriculum/ │ lessons/ │ exercises/                     │
└─────────────────────────────────────────────────────────┘
```

### Принципы

1. **Контент отделён от кода** — уроки хранятся в JSON/YAML, бот только собирает и отправляет
2. **Прогресс пользователя** — отслеживание пройденных уроков, ошибок, слов для повторения
3. **Интервальное повторение (SRS)** — алгоритм SM-2 или упрощённый вариант для слов и правил
4. **Graceful degradation** — если пользователь пропустил дни, бот не «ломается», а предлагает наверстать

---

## 4. Технологический стек

| Компонент | Технология | Обоснование |
|-----------|------------|-------------|
| Язык | **Python 3.11+** | Богатая экосистема для ботов |
| Telegram SDK | **python-telegram-bot v21+** | Async, активная поддержка |
| Планировщик | **APScheduler** | Встроенный cron, простая настройка |
| БД | **SQLite** (MVP) → PostgreSQL (prod) | Простота старта, миграция позже |
| ORM | **SQLAlchemy 2.0** | Типизация, миграции через Alembic |
| Конфиг | **pydantic-settings** | Валидация env-переменных |
| Деплой | **Docker** + VPS / Railway / Fly.io | Низкая стоимость, автоперезапуск |
| Логирование | **structlog** | Структурированные логи |

### Зависимости (requirements.txt)

```
python-telegram-bot[job-queue]>=21.0
APScheduler>=3.10
SQLAlchemy>=2.0
alembic>=1.13
pydantic-settings>=2.0
structlog>=24.0
python-dotenv>=1.0
```

---

## 5. Структура ежедневного урока

Каждый урок — последовательность сообщений в Telegram:

### 5.1. Приветствие и контекст (1 сообщение)

```
📅 Урок 12 из 90 | День 12
🎯 Тема: «В аптеке» (Beim Apotheker)

Сегодня выучим слова для похода в аптеку
и повторим Dativ после предлога «bei».
```

### 5.2. Новая лексика (1–2 сообщения)

| Немецкий | Русский | Пример |
|----------|---------|--------|
| die Apotheke | аптека | Ich gehe zur Apotheke. |
| das Rezept | рецепт | Haben Sie ein Rezept? |
| die Tablette | таблетка | Nehmen Sie 2 Tabletten. |
| ... | ... | ... |

Формат: inline-кнопки «✅ Знаю» / «❓ Повторить позже» для каждого слова.

### 5.3. Повторение (1 сообщение)

- **2–3 слова** из уроков 3–7 дней назад (по SRS)
- **1 грамматическое правило** из прошлых уроков (краткая формулировка + мини-пример)

```
🔄 Повторение

Слово: der Termin (встреча, приём)
→ Ich habe morgen einen Termin beim Arzt.

Правило: Dativ после «bei» + Person/Ort
→ bei dem Arzt → beim Arzt
```

### 5.4. Чтение (2 сообщения)

**Текст** (80–120 слов, уровень A2):

```
📖 Текст для чтения

Gestern war Maria krank. Sie hatte Fieber und Husten.
Am Morgen ist sie zur Apotheke gegangen...
[полный текст]
```

**Вопросы** (3 вопроса, inline-кнопки с вариантами):

```
❓ Вопрос 1: Warum ist Maria zur Apotheke gegangen?
  A) Sie braucht ein Rezept
  B) Sie hat Kopfschmerzen
  C) Sie kauft Vitamine
```

После ответа — мгновенная обратная связь (✅/❌ + объяснение).

### 5.5. Грамматика (1–2 сообщения)

```
📝 Грамматика: Präposition «zu» + Dativ

«zu» = «к, в (направление к месту)»
→ zur Apotheke, zum Arzt, zur Schule

Задание: Выберите правильный вариант:
„Ich gehe ___ Supermarkt."
  A) zum   B) zur   C) zu dem
```

### 5.6. Итог (1 сообщение)

```
✅ Урок 12 завершён!

Выучено слов: 6 новых + 3 повторённых
Правильных ответов: 4/5

Завтра: тема «На почте» (Auf der Post)
```

---

## 6. Программа обучения (90 дней)

### Блок 1: Повседневная жизнь (дни 1–30)

| Неделя | Темы | Грамматика |
|--------|------|------------|
| 1 | Знакомство, семья, дом | Possessivpronomen, sein/haben |
| 2 | Покупки, еда, ресторан | Akkusativ, Artikel |
| 3 | Город, транспорт, направления | Präpositionen (in, an, auf) |
| 4 | Здоровье, аптека, врач | Dativ, Präpositionen (bei, zu) |

### Блок 2: Работа и учёба (дни 31–60)

| Неделя | Темы | Грамматика |
|--------|------|------------|
| 5 | Работа, профессии, расписание | Modalverben, trennbare Verben |
| 6 | Учёба, хобби, свободное время | Perfekt (regelmäßig/unregelmäßig) |
| 7 | Путешествия, отель, аэропорт | Futur I, Präpositionen (nach, von) |
| 8 | Погода, природа, сезоны | Komparativ/Superlativ |

### Блок 3: Общение и культура (дни 61–90)

| Неделя | Темы | Грамматика |
|--------|------|------------|
| 9 | Телефон, интернет, СМИ | Konjunktiv II (würde) |
| 10 | Праздники, традиции | Präteritum (sein, haben, Modalverben) |
| 11 | Эмоции, мнения, советы | weil/denn, Konjunktiv II (könnte) |
| 12 | Повторение + мини-тест A2 | Все пройденные темы |

---

## 7. Интервальное повторение (SRS)

### Алгоритм (упрощённый SM-2)

```
При первом показе слова: interval = 1 день
При правильном ответе «Знаю»: interval × 2.5
При «Повторить позже»: interval = 1 день
Максимальный interval: 30 дней
```

### Что повторяется

| Тип | Когда | Сколько |
|-----|-------|---------|
| Слова | Каждый урок | 2–3 слова |
| Грамматика | Каждые 3–5 дней | 1 правило |
| Мини-тест | Каждые 7 дней | 5 вопросов по неделе |

---

## 8. Команды бота

| Команда | Описание |
|---------|----------|
| `/start` | Регистрация, приветствие, выбор времени урока |
| `/today` | Получить сегодняшний урок (если ещё не отправлен) |
| `/review` | Дополнительное повторение слов |
| `/progress` | Статистика: дни, слова, точность |
| `/settings` | Время отправки, пауза, сброс прогресса |
| `/help` | Справка по командам |

### Настройки пользователя

- **Время урока** — по умолчанию 09:00 (Europe/Moscow)
- **Часовой пояс** — автоопределение или ручной выбор
- **Пауза** — приостановить уроки на N дней (отпуск)

---

## 9. Структура проекта

```
german-a2-telegram-bot/
├── PLAN.md                    # Этот файл
├── README.md
├── .env.example
├── .gitignore
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
├── pyproject.toml
│
├── bot/
│   ├── __init__.py
│   ├── main.py                # Точка входа
│   ├── config.py              # Настройки (pydantic-settings)
│   │
│   ├── handlers/
│   │   ├── __init__.py
│   │   ├── start.py           # /start, регистрация
│   │   ├── lesson.py          # Отправка и прохождение урока
│   │   ├── review.py          # /review
│   │   ├── progress.py        # /progress
│   │   └── settings.py        # /settings
│   │
│   ├── services/
│   │   ├── lesson_engine.py   # Сборка урока из контента + SRS
│   │   ├── srs.py             # Интервальное повторение
│   │   └── scheduler.py       # Ежедневная рассылка
│   │
│   ├── models/
│   │   ├── __init__.py
│   │   ├── user.py
│   │   ├── progress.py
│   │   └── vocabulary.py
│   │
│   └── db/
│       ├── __init__.py
│       ├── database.py
│       └── migrations/        # Alembic
│
├── content/
│   ├── curriculum.yaml        # 90-дневный план (темы, грамматика)
│   ├── lessons/
│   │   ├── day_001.yaml
│   │   ├── day_002.yaml
│   │   └── ...
│   ├── grammar/
│   │   ├── dativ.yaml
│   │   ├── perfekt.yaml
│   │   └── ...
│   └── vocabulary/
│       └── a2_wordlist.yaml     # Полный список слов A2
│
└── tests/
    ├── test_lesson_engine.py
    ├── test_srs.py
    └── test_handlers.py
```

---

## 10. Формат контента урока (YAML)

```yaml
# content/lessons/day_012.yaml
day: 12
title: "В аптеке"
title_de: "Beim Apotheker"
block: 1
week: 2

vocabulary:
  - word: "die Apotheke"
    translation: "аптека"
    example: "Ich gehe zur Apotheke."
    example_ru: "Я иду в аптеку."
  - word: "das Rezept"
    translation: "рецепт"
    example: "Haben Sie ein Rezept?"
    example_ru: "У вас есть рецепт?"

grammar:
  rule_id: "dativ_bei"
  title: "Dativ после предлога «bei»"
  explanation: |
    Предлог «bei» требует Dativ.
    bei + dem = beim (у врача)
  exercise:
    question: "Ich bin ___ Arzt."
    options:
      - text: "beim"
        correct: true
      - text: "beiden"
        correct: false
      - text: "bei der"
        correct: false
    explanation: "beim = bei dem (Dativ, мужской род)"

reading:
  title: "Maria ist krank"
  text: |
    Gestern war Maria krank. Sie hatte Fieber und Husten.
    Am Morgen ist sie zur Apotheke gegangen...
  questions:
    - question: "Warum ist Maria zur Apotheke gegangen?"
      options:
        - text: "Sie braucht Medikamente"
          correct: true
        - text: "Sie kauft Vitamine"
          correct: false
        - text: "Sie holt ein Paket"
          correct: false
      explanation: "Maria braucht Medikamente gegen Fieber."

review_grammar_ids:
  - "akkusativ_artikel"    # из day_005
review_vocabulary_from_days:
  - 5
  - 8
  - 10
```

---

## 11. Схема базы данных

```sql
-- Пользователи
CREATE TABLE users (
    id          INTEGER PRIMARY KEY,
    telegram_id BIGINT UNIQUE NOT NULL,
    username    TEXT,
    timezone    TEXT DEFAULT 'Europe/Moscow',
    lesson_time TIME DEFAULT '09:00',
    current_day INTEGER DEFAULT 1,
    is_paused   BOOLEAN DEFAULT FALSE,
    created_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Прогресс по урокам
CREATE TABLE lesson_progress (
    id          INTEGER PRIMARY KEY,
    user_id     INTEGER REFERENCES users(id),
    day         INTEGER NOT NULL,
    completed   BOOLEAN DEFAULT FALSE,
    score       INTEGER,          -- правильных ответов
    total       INTEGER,          -- всего вопросов
    completed_at TIMESTAMP
);

-- SRS: слова пользователя
CREATE TABLE user_vocabulary (
    id          INTEGER PRIMARY KEY,
    user_id     INTEGER REFERENCES users(id),
    word        TEXT NOT NULL,
    ease_factor REAL DEFAULT 2.5,
    interval    INTEGER DEFAULT 1,  -- дней до повторения
    repetitions INTEGER DEFAULT 0,
    next_review DATE,
    last_review DATE
);

-- SRS: грамматические правила
CREATE TABLE user_grammar (
    id          INTEGER PRIMARY KEY,
    user_id     INTEGER REFERENCES users(id),
    rule_id     TEXT NOT NULL,
    ease_factor REAL DEFAULT 2.5,
    interval    INTEGER DEFAULT 3,
    next_review DATE,
    last_review DATE
);
```

---

## 12. Этапы разработки

### Фаза 0: Подготовка (1–2 дня)
- [ ] Создать репозиторий, настроить окружение
- [ ] Получить токен бота у [@BotFather](https://t.me/BotFather)
- [ ] Написать `curriculum.yaml` (90 дней — темы и грамматика)
- [ ] Подготовить контент для первых 7 уроков

### Фаза 1: MVP (5–7 дней)
- [ ] Базовая структура проекта (bot/, content/, tests/)
- [ ] `/start` — регистрация пользователя
- [ ] `/today` — отправка урока из YAML
- [ ] Inline-кнопки для ответов на вопросы
- [ ] SQLite + модели пользователя и прогресса
- [ ] Ручной запуск урока (без планировщика)

### Фаза 2: Планировщик и SRS (3–4 дня)
- [ ] APScheduler — ежедневная рассылка в заданное время
- [ ] Алгоритм интервального повторения
- [ ] Блок «Повторение» в каждом уроке
- [ ] `/settings` — выбор времени урока

### Фаза 3: Контент (10–14 дней)
- [ ] Написать 30 уроков (блок 1)
- [ ] Создать YAML-файлы для грамматических правил
- [ ] Составить wordlist A2 (~500 слов для 90 дней)
- [ ] Написать тексты для чтения (80–120 слов каждый)

### Фаза 4: Полировка (3–5 дней)
- [ ] `/progress` — статистика и мотивация
- [ ] `/review` — дополнительное повторение
- [ ] Обработка edge cases (пропуск дней, пауза)
- [ ] Docker + деплой на VPS

### Фаза 5: Расширение (по необходимости)
- [ ] Уроки 31–90 (блоки 2 и 3)
- [ ] Еженедельный мини-тест
- [ ] Аудио произношение (TTS или записи)
- [ ] PostgreSQL для продакшена
- [ ] Админ-панель для управления контентом

---

## 13. Деплой

### Вариант A: VPS (рекомендуется)

```yaml
# docker-compose.yml
services:
  bot:
    build: .
    restart: always
    env_file: .env
    volumes:
      - ./data:/app/data  # SQLite
```

```bash
# .env
TELEGRAM_BOT_TOKEN=your_token_here
DATABASE_URL=sqlite:///data/bot.db
DEFAULT_TIMEZONE=Europe/Moscow
DEFAULT_LESSON_TIME=09:00
```

### Вариант B: Railway / Fly.io
- Push в GitHub → автодеплой
- Persistent volume для SQLite
- ~$5/мес

### Мониторинг
- Healthcheck endpoint (опционально)
- structlog → stdout → Docker logs
- UptimeRobot для проверки доступности

---

## 14. Риски и митигация

| Риск | Вероятность | Митигация |
|------|-------------|-----------|
| Нехватка контента (90 уроков) | Высокая | Начать с 30, добавлять по блокам |
| Пользователь бросает через неделю | Средняя | Мотивация: streak, progress, напоминания |
| Telegram API rate limits | Низкая | Batch-отправка, задержки между сообщениями |
| Ошибки в грамматике контента | Средняя | Ревью носителем / проверенные учебники |
| Потеря данных SQLite | Низкая | Ежедневный бэкап, миграция на PostgreSQL |

---

## 15. Метрики успеха

- **Retention D7** — % пользователей, прошедших 7 уроков подряд
- **Completion rate** — % завершённых уроков от отправленных
- **Accuracy** — средний % правильных ответов
- **Vocabulary mastery** — слова с interval ≥ 14 дней

---

## 16. Следующий шаг

После утверждения плана — **Фаза 0 + Фаза 1 (MVP)**:
1. Инициализация проекта (структура, зависимости)
2. Базовый бот с `/start` и `/today`
3. Первый урок в YAML-формате
4. Локальный запуск и тестирование
