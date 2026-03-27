# Setup Guide

## Требования

- Python 3.10+
- pip
- n8n (self-hosted или cloud)
- Telegram Bot token (от @BotFather)
- OpenAI API key

## Шаг 1: Создать Telegram бота

1. Открыть Telegram, найти [@BotFather](https://t.me/BotFather)
2. Отправить `/newbot`, следовать инструкциям
3. Сохранить **токен бота** (выглядит как `123456:ABC-DEF...`)
4. Начать чат с ботом, отправить любое сообщение
5. Получить **chat ID**:
   ```bash
   curl https://api.telegram.org/bot<ВАШ_ТОКЕН>/getUpdates
   ```
   Найти `message.chat.id` в ответе

## Шаг 2: Установить зависимости

```bash
pip install -r requirements.txt
```

## Шаг 3: Настроить переменные

```bash
cd mcp-client
cp .env.example .env
```

Отредактировать `.env`:
```env
OPENAI_API_KEY=sk-...
TELEGRAM_BOT_TOKEN=123456:ABC-DEF...
TELEGRAM_CHAT_ID=123456789
```

## Шаг 4: Проверить (CLI режим)

```bash
cd mcp-client
python client.py "Какие тренды в AI агентах в 2025?"
```

Что произойдёт:
1. Запустится MCP Server автоматически
2. LLM решит что искать
3. Найдёт и прочитает источники
4. Сделает выжимку
5. Отправит результат в Telegram

## Шаг 5: HTTP сервер (для n8n)

```bash
cd mcp-client
python http_server.py
```

Сервер на `http://localhost:3200`.

Проверить:
```bash
curl -X POST http://localhost:3200/research \
  -H "Content-Type: application/json" \
  -d '{"query": "Последние новости об OpenAI"}'
```

## Шаг 6: Импортировать n8n workflows

### Вариант A: Telegram триггер (интерактивный)

1. Открыть n8n
2. **Workflows** → **Import from File**
3. Выбрать `n8n-workflows/research-agent-telegram.json`
4. Настроить узлы **Telegram Trigger** и **Send to Telegram** с вашим токеном
5. Активировать workflow

Теперь отправьте `/research Что такое протокол MCP?` вашему боту!

### Вариант B: По расписанию (ежедневный брифинг)

1. Импортировать `n8n-workflows/research-agent-scheduled.json`
2. Отредактировать темы в узле **Pick Research Topic**
3. Активировать workflow

## Как устроен цикл агента

```
Запрос → LLM думает → вызывает инструмент → MCP Server выполняет →
→ результат → LLM думает → вызывает следующий инструмент → ... →
→ финальный ответ → Telegram
```

Каждый шаг — это итерация. LLM сам решает какой инструмент вызвать и когда остановиться.

## Расширение проекта

Идеи для практики:

1. **Добавить инструменты** в `server.py`:
   - `get_weather` — погода через wttr.in
   - `github_search` — поиск репозиториев
   - `translate` — перевод текста

2. **Поменять LLM** — попробовать Claude, Gemini или локальный Ollama

3. **Добавить память** — хранить прошлые исследования в SQLite

4. **Украсить Telegram** — inline кнопки, картинки, потоки

## Решение проблем

**MCP Server не запускается:**
- Проверить Python версию (3.10+)
- Проверить `pip install -r requirements.txt`

**Нет результатов поиска:**
- DuckDuckGo может ограничивать — подождать минуту
- Попробовать другой запрос

**Telegram не отправляет:**
- Проверить токен и chat ID
- Убедиться что боту отправлено хотя бы одно сообщение
- Проверить что бот не заблокирован

**n8n не подключается:**
- Убедиться что HTTP сервер работает на порту 3200
- Проверить URL в n8n HTTP Request
