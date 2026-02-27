# 📊 SMIbot — Telegram Media Analysis Bot

Telegram-бот для сравнительного анализа тональности и ключевых тем из различных новостных источников — Telegram-каналов и Twitter/X аккаунтов.

## Возможности

- 📨 Парсинг публичных Telegram-каналов (через Telethon)
- 🐦 Парсинг Twitter/X аккаунтов (через twikit — бесплатно)
- 🔍 Поиск по ключевым словам
- 📊 Анализ тональности (ruBERT sentiment model)
- 🔑 Извлечение ключевых слов (TF-IDF)
- ⚖️ Сравнение источников «бок о бок»

## Быстрый старт

### 1. Установка зависимостей

```bash
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### 2. PostgreSQL

Создайте базу данных:

```sql
CREATE USER smibot WITH PASSWORD 'smibot';
CREATE DATABASE smibot OWNER smibot;
```

### 3. Настройка

```bash
cp .env.example .env
# Заполните .env своими данными
```

**Необходимые токены:**

| Параметр | Где получить |
|---|---|
| `TELEGRAM_BOT_TOKEN` | [@BotFather](https://t.me/BotFather) |
| `TELEGRAM_API_ID` + `TELEGRAM_API_HASH` | [my.telegram.org](https://my.telegram.org) |
| `TWITTER_USERNAME` + `TWITTER_EMAIL` + `TWITTER_PASSWORD` | Ваш Twitter/X аккаунт |
| `DATABASE_URL` | Ваша PostgreSQL строка подключения |

### 4. Запуск

```bash
python main.py
```

## Команды бота

| Команда | Описание |
|---|---|
| `/start` | Приветственное сообщение |
| `/add_source` | Добавить Telegram-канал или Twitter аккаунт |
| `/my_sources` | Показать сохранённые источники |
| `/compare` | Сравнить 2+ источника по ключевым словам |
| `/help` | Справка |
| `/cancel` | Отмена текущего действия |

## Структура проекта

```
SMIbot/
├── main.py                     # Entry point
├── requirements.txt
├── .env.example
├── app/
│   ├── config.py               # Pydantic settings
│   ├── database/
│   │   ├── models.py           # SQLAlchemy ORM models
│   │   └── session.py          # Async session factory
│   ├── parsers/
│   │   ├── base.py             # Abstract parser interface
│   │   ├── telegram_parser.py  # Telethon channel reader
│   │   └── twitter_parser.py   # twikit scraper
│   ├── analysis/
│   │   ├── sentiment.py        # HuggingFace sentiment pipeline
│   │   ├── keywords.py         # TF-IDF keyword extraction
│   │   └── comparator.py       # Orchestrates comparison
│   └── bot/
│       ├── handlers.py         # Telegram bot commands
│       └── formatters.py       # Message formatting
```
