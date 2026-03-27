# MCP Research Agent 🔍

AI-исследовательский агент на **Python**: MCP + n8n + Telegram.

## Архитектура

```
┌─────────────┐      ┌──────────────┐      ┌─────────────┐      ┌──────────┐
│  n8n        │─────▶│  MCP Client  │─────▶│  MCP Server │─────▶│ Telegram │
│  (триггер)  │      │  (мозг)      │      │  (инструм.) │      │ (итог)   │
└─────────────┘      └──────────────┘      └─────────────┘      └──────────┘
```

### Как работает

1. **n8n** запускает агента через webhook (вручную, по расписанию или по событию)
2. **MCP Client** получает запрос, подключается к MCP Server, LLM решает какие инструменты вызывать
3. **MCP Server** предоставляет инструменты: веб-поиск, парсинг страниц, суммаризация
4. **Telegram Bot** доставляет отформатированный результат

## Структура

```
mcp-research-agent/
├── requirements.txt
├── mcp-server/
│   └── server.py            ← MCP сервер (3 инструмента)
├── mcp-client/
│   ├── client.py            ← CLI режим + функция research()
│   ├── http_server.py       ← HTTP сервер для n8n
│   └── .env.example
├── n8n-workflows/
│   ├── research-agent-telegram.json   ← Триггер от сообщения
│   └── research-agent-scheduled.json  ← По расписанию
└── docs/
    ├── SETUP.md
    └── ARCHITECTURE.md
```

## Быстрый старт

```bash
# 1. Клонировать
git clone <repo> && cd mcp-research-agent

# 2. Установить зависимости
pip install -r requirements.txt

# 3. Настроить
cp mcp-client/.env.example mcp-client/.env
# Отредактировать .env — вставить API ключи

# 4. Проверить (CLI режим)
cd mcp-client
python client.py "Что нового в мире AI агентов?"

# 5. HTTP сервер (для n8n)
python http_server.py

# 6. Импортировать workflow в n8n (опционально)
# Файлы в n8n-workflows/
```

## Переменные окружения

```env
# mcp-client/.env
OPENAI_API_KEY=sk-...
TELEGRAM_BOT_TOKEN=123456:ABC-DEF...
TELEGRAM_CHAT_ID=123456789
MCP_SERVER_PATH=../mcp-server/server.py
PORT=3200
```

## Инструменты MCP Server

| Инструмент | Что делает |
|-----------|-----------|
| `web_search` | Поиск через DuckDuckGo (без API ключа) |
| `scrape_page` | Извлечение текста со страницы |
| `summarize` | Экстрактивная саммаризация |

## Лицензия

MIT
