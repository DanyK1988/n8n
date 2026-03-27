"""
MCP Research Server
Инструменты: web_search, scrape_page, summarize
"""

from mcp.server.fastmcp import FastMCP
import httpx
from bs4 import BeautifulSoup
from collections import Counter
import re
import math

# ─── Server ──────────────────────────────────────────────────────

mcp = FastMCP("research-server")


# ─── Tool: web_search ────────────────────────────────────────────

@mcp.tool()
def web_search(query: str, max_results: int = 5) -> str:
    """Поиск в интернете через DuckDuckGo. Возвращает список результатов с заголовками, URL и описаниями."""

    max_results = min(max(max_results, 1), 10)

    try:
        url = "https://html.duckduckgo.com/html/"
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
        }

        with httpx.Client(timeout=15) as client:
            response = client.post(url, data={"q": query}, headers=headers)

        if response.status_code != 200:
            return f"Ошибка поиска: HTTP {response.status_code}"

        soup = BeautifulSoup(response.text, "lxml")
        results = []

        for result in soup.select(".result")[:max_results]:
            title_el = result.select_one(".result__title a")
            snippet_el = result.select_one(".result__snippet")

            if not title_el:
                continue

            title = title_el.get_text(strip=True)
            href = title_el.get("href", "")

            # DuckDuckGo оборачивает URL — достаём настоящий
            if "uddg=" in href:
                from urllib.parse import urlparse, parse_qs, unquote
                parsed = urlparse(href)
                params = parse_qs(parsed.query)
                href = unquote(params.get("uddg", [href])[0])

            snippet = snippet_el.get_text(strip=True) if snippet_el else ""

            if title and href:
                results.append({"title": title, "url": href, "snippet": snippet})

        if not results:
            return f'Результаты не найдены для: "{query}"'

        lines = []
        for i, r in enumerate(results, 1):
            lines.append(f'{i}. **{r["title"]}**\n   {r["url"]}\n   {r["snippet"]}')

        return f'Результаты поиска "{query}":\n\n' + "\n\n".join(lines)

    except Exception as e:
        return f"Ошибка поиска: {e}"


# ─── Tool: scrape_page ───────────────────────────────────────────

@mcp.tool()
def scrape_page(url: str, max_chars: int = 5000) -> str:
    """Получить и извлечь текстовое содержимое со страницы. Подходит для чтения статей и документации."""

    try:
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
        }

        with httpx.Client(timeout=15, follow_redirects=True) as client:
            response = client.get(url, headers=headers)

        if response.status_code != 200:
            return f"Ошибка: HTTP {response.status_code} при загрузке {url}"

        soup = BeautifulSoup(response.text, "lxml")

        # Убираем мусор
        for tag in soup.select("script, style, nav, footer, header, aside, iframe, noscript, svg"):
            tag.decompose()

        # Пробуем найти основной контент
        article = soup.select_one("article") or soup.select_one("main") or soup.select_one("body")

        text = article.get_text(separator=" ", strip=True) if article else ""
        # Чистим пробелы
        text = re.sub(r"\s+", " ", text).strip()[:max_chars]

        title = soup.title.string.strip() if soup.title and soup.title.string else "Без заголовка"

        return f"📄 {title}\n\n{text}"

    except Exception as e:
        return f"Ошибка при загрузке {url}: {e}"


# ─── Tool: summarize ─────────────────────────────────────────────

@mcp.tool()
def summarize(text: str, max_sentences: int = 5) -> str:
    """Создать краткую выжимку из текста. Выбирает наиболее важные предложения на основе частоты слов."""

    # Разбиваем на предложения
    sentences = [s.strip() for s in re.split(r"[.!?]+", text) if len(s.strip()) > 20]

    if not sentences:
        return "Текст слишком короток для саммаризации."

    # Частотный анализ слов
    words = re.findall(r"\b\w{4,}\b", text.lower())
    freq = Counter(words)

    # Оцениваем каждое предложение
    scored = []
    for i, sentence in enumerate(sentences):
        s_words = re.findall(r"\b\w{4,}\b", sentence.lower())
        if not s_words:
            scored.append((i, 0))
            continue
        score = sum(freq.get(w, 0) for w in s_words) / len(s_words)
        scored.append((i, score))

    # Берём топ N, сохраняем порядок
    top = sorted(scored, key=lambda x: x[1], reverse=True)[:max_sentences]
    top_sorted = sorted(top, key=lambda x: x[0])

    summary = ". ".join(sentences[i] for i, _ in top_sorted) + "."

    return f"📝 Краткое содержание ({len(top_sorted)} предложений из {len(sentences)}):\n\n{summary}"


# ─── Запуск ──────────────────────────────────────────────────────

if __name__ == "__main__":
    mcp.run(transport="stdio")
