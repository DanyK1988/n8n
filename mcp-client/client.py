"""
MCP Research Client
Подключается к MCP Server, использует LLM для оркестрации инструментов,
отправляет результаты в Telegram.
"""

import asyncio
import json
import os
import sys
from datetime import datetime

from dotenv import load_dotenv
from openai import OpenAI
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

load_dotenv()

# ─── Config ──────────────────────────────────────────────────────

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID")
MCP_SERVER_PATH = os.getenv("MCP_SERVER_PATH", "../mcp-server/server.py")

if not OPENAI_API_KEY:
    print("❌ Нужен OPENAI_API_KEY в .env")
    sys.exit(1)


# ─── Telegram ────────────────────────────────────────────────────

def send_telegram(text: str):
    """Отправить сообщение в Telegram (или вывести в консоль, если не настроен)."""

    if not TELEGRAM_BOT_TOKEN or not TELEGRAM_CHAT_ID:
        print("⚠️  Telegram не настроен, вывожу в консоль:")
        print(text)
        return

    import httpx

    url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"

    # Telegram макс. 4096 символов
    chunks = [text[:4000] + "\n\n... (обрезано)"] if len(text) > 4000 else [text]

    for chunk in chunks:
        try:
            with httpx.Client(timeout=10) as client:
                resp = client.post(url, json={
                    "chat_id": TELEGRAM_CHAT_ID,
                    "text": chunk,
                    "parse_mode": "Markdown",
                    "disable_web_page_preview": True,
                })
                if not resp.is_success:
                    print(f"Telegram ошибка: {resp.text}")
        except Exception as e:
            print(f"Telegram ошибка: {e}")


# ─── MCP → OpenAI конвертер ──────────────────────────────────────

def mcp_tools_to_openai(tools) -> list:
    """Конвертирует MCP инструменты в формат OpenAI function calling."""

    openai_tools = []
    for tool in tools:
        openai_tools.append({
            "type": "function",
            "function": {
                "name": tool.name,
                "description": tool.description or "",
                "parameters": tool.inputSchema or {"type": "object", "properties": {}},
            },
        })
    return openai_tools


# ─── Главная функция исследования ────────────────────────────────

async def research(query: str) -> str:
    """Запустить исследование: MCP Server предоставляет инструменты, LLM решает что вызывать."""

    print(f'🔍 Исследую: "{query}"')

    server_params = StdioServerParameters(
        command="python",
        args=[MCP_SERVER_PATH],
    )

    async with stdio_client(server_params) as (read_stream, write_stream):
        async with ClientSession(read_stream, write_stream) as session:
            # 1. Инициализация и discovery
            await session.initialize()
            tools_result = await session.list_tools()
            tools = tools_result.tools

            print(f"📦 Инструменты: {', '.join(t.name for t in tools)}")

            openai_tools = mcp_tools_to_openai(tools)
            client = OpenAI(api_key=OPENAI_API_KEY)

            # 2. Начинаем диалог с LLM
            messages = [
                {
                    "role": "system",
                    "content": """Ты — исследовательский агент. Твоя задача — глубоко изучить тему, используя доступные инструменты.

ПРАВИЛА:
- Используй web_search для поиска информации
- Используй scrape_page для чтения наиболее релевантных статей (2-3 максимум)
- Используй summarize для создания краткой выжимки из длинных текстов
- Всегда указывай источники с URL
- Пиши финальный ответ на языке запроса

ФОРМАТ ОТВЕТА:
📊 [Краткое резюме находок]
🔗 Источники: [список URL]
""",
                },
                {
                    "role": "user",
                    "content": f"Исследуй эту тему: {query}",
                },
            ]

            # 3. Цикл агента: LLM решает какой инструмент вызвать
            max_iterations = 10

            for iteration in range(max_iterations):
                print(f"\n🔄 Итерация {iteration + 1}/{max_iterations}")

                response = client.chat.completions.create(
                    model="gpt-4o-mini",
                    messages=messages,
                    tools=openai_tools,
                    tool_choice="auto",
                    temperature=0.3,
                )

                choice = response.choices[0]

                # Нет вызовов инструментов — готов финальный ответ
                if not choice.message.tool_calls:
                    final_answer = choice.message.content
                    print("\n✅ Исследование завершено!")

                    telegram_msg = (
                        f"🔍 *Research:* {query}\n\n"
                        f"{final_answer}\n\n"
                        f"⏱ _{datetime.now().strftime('%Y-%m-%d %H:%M')}_"
                    )
                    send_telegram(telegram_msg)
                    return final_answer

                # 4. Выполняем вызовы инструментов через MCP Server
                messages.append(choice.message)

                for tool_call in choice.message.tool_calls:
                    name = tool_call.function.name
                    args = json.loads(tool_call.function.arguments)

                    print(f"🔧 Вызываю: {name}({json.dumps(args, ensure_ascii=False)[:80]}...)")

                    try:
                        result = await session.call_tool(name, args)
                        tool_text = "\n".join(
                            block.text for block in result.content if hasattr(block, "text")
                        )
                        print(f"   → {tool_text[:120]}...")

                        messages.append({
                            "role": "tool",
                            "tool_call_id": tool_call.id,
                            "content": tool_text,
                        })
                    except Exception as e:
                        print(f"   → Ошибка: {e}")
                        messages.append({
                            "role": "tool",
                            "tool_call_id": tool_call.id,
                            "content": f"Ошибка: {e}",
                        })

            # Достигнут лимит итераций
            fallback = "Исследование неполное: достигнут лимит итераций."
            send_telegram(f"⚠️ {fallback}")
            return fallback


# ─── CLI точка входа ─────────────────────────────────────────────

def main():
    if len(sys.argv) < 2:
        print("Использование: python client.py 'ваш запрос'")
        print("         или: python client.py   (запускает HTTP сервер для n8n)")
        sys.exit(1)

    query = sys.argv[1]
    result = asyncio.run(research(query))
    print("\n--- РЕЗУЛЬТАТ ---")
    print(result)


if __name__ == "__main__":
    main()
