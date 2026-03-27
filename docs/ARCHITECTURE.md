# Architecture

## Что такое MCP (Model Context Protocol)?

MCP — открытый протокол от Anthropic, стандартизирующий подключение AI-приложений к внешним инструментам и данным.

Представь это как **"USB-C для AI-инструментов"** — один протокол, много подключений.

### Ключевые понятия

```
┌────────────┐         MCP Protocol          ┌────────────┐
│            │  ──────── stdio ────────────▶  │            │
│ MCP Client │                                │ MCP Server │
│ (мозг)     │  ◀────── результаты ─────────  │ (инструм.) │
│            │  ──────── вызовы ───────────▶  │            │
└────────────┘                                └────────────┘
```

- **Server**: предоставляет инструменты, ресурсы, промпты
- **Client**: подключается, обнаруживает возможности, вызывает инструменты
- **Transport**: stdio (локально) или HTTP+SSE (удалённо)

### Зачем MCP?

До MCP: каждому инструменту нужна своя интеграция
```
AI ──custom──▶ Google Maps
  ──custom──▶ GitHub
  ──custom──▶ Slack
```

После MCP: один протокол для всего
```
AI ──MCP──▶ Google Maps Server
  ──MCP──▶ GitHub Server
  ──MCP──▶ Slack Server
```

## Как проект использует MCP

### Server (`mcp-server/server.py`)

Использует `mcp.server.fastmcp.FastMCP` с декоратором `@mcp.tool()`:

```python
@mcp.tool()
def web_search(query: str, max_results: int = 5) -> str:
    """Поиск в интернете..."""
    # ... логика ...
    return results
```

Каждый инструмент:
- Имеет имя и описание (показывается LLM)
- Имеет типизированные параметры (Python type hints)
- Возвращает строку с результатом

### Client (`mcp-client/client.py`)

1. Запускает MCP Server как подпроцесс (stdio transport)
2. Вызывает `list_tools()` для discovery инструментов
3. Конвертирует MCP инструменты → формат OpenAI function calling
4. Запускает цикл агента:
   - Отправляет сообщения + инструменты в LLM
   - LLM решает какой вызвать (или даёт финальный ответ)
   - Выполняет через `call_tool()` на MCP Server
   - Результат кормит обратно в LLM
   - Повторяет пока LLM не остановится

### Интеграция с n8n

```
Сообщение Telegram → n8n Trigger → HTTP POST → http_server.py → Client → MCP Server → Telegram
```

n8n — "клей" между Telegram и нашим HTTP сервером.

## Поток данных

```
Пользователь пишет "/research AI тренды" в Telegram
        │
        ▼
┌──────────────────┐
│ n8n Telegram      │
│ Trigger node      │
└────────┬─────────┘
         │
         ▼
┌──────────────────┐
│ n8n Filter       │  (только /research)
└────────┬─────────┘
         │
         ▼
┌──────────────────┐
│ n8n HTTP Request │  POST /research {query: "AI тренды"}
└────────┬─────────┘
         │
         ▼
┌──────────────────┐
│ http_server.py   │  Flask приём
└────────┬─────────┘
         │
         ▼
┌──────────────────┐     ┌──────────────────┐
│ Цикл агента      │────▶│ MCP Server       │
│ (OpenAI + tools) │◀────│ (search/scrape)  │
└────────┬─────────┘     └──────────────────┘
         │
         ▼
┌──────────────────┐
│ Telegram API     │  отправка результата
└──────────────────┘
```

## Почему так?

### stdio transport?
Для локальной разработки проще всего — без сети, без авторизации. MCP Server работает как дочерний процесс.

### DuckDuckGo?
Бесплатно, без API ключа. Для продакшена лучше Google Custom Search или Brave Search API.

### Экстрактивная саммаризация?
MCP Server не использует LLM — только "сырые" инструменты. "Мозг" на стороне клиента.

### Два entry point?
- `client.py` — CLI режим для тестирования
- `http_server.py` — HTTP режим для n8n

Одна функция `research()`, два интерфейса.
