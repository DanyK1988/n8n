"""
HTTP сервер для интеграции с n8n.
Принимает POST /research и запускает исследование.
"""

import os
import asyncio
from datetime import datetime

from dotenv import load_dotenv
from flask import Flask, request, jsonify

from client import research

load_dotenv()

app = Flask(__name__)

PORT = int(os.getenv("PORT", 3200))
WEBHOOK_API_KEY = os.getenv("WEBHOOK_API_KEY", "")


# ─── Auth (опционально) ─────────────────────────────────────────

def check_auth():
    """Проверить API-ключ, если настроен."""
    if not WEBHOOK_API_KEY:
        return True
    token = request.headers.get("X-Api-Key") or request.args.get("api_key")
    return token == WEBHOOK_API_KEY


# ─── Health check ────────────────────────────────────────────────

@app.route("/health", methods=["GET"])
def health():
    return jsonify({"status": "ok", "timestamp": datetime.now().isoformat()})


# ─── Research endpoint (вызывается из n8n) ───────────────────────

@app.route("/research", methods=["POST"])
def do_research():
    if not check_auth():
        return jsonify({"error": "Unauthorized"}), 401

    data = request.get_json(silent=True) or {}
    query = data.get("query", "").strip()

    if not query:
        return jsonify({
            "error": "Нет поля 'query'",
            "example": {"query": "Что нового в мире AI?"},
        }), 400

    print(f"\n{'=' * 60}")
    print(f"📩 Новый запрос: \"{query}\"")
    print("=" * 60)

    try:
        # research() асинхронная — запускаем в event loop
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        result = loop.run_until_complete(research(query))
        loop.close()

        return jsonify({
            "success": True,
            "query": query,
            "result": result,
            "timestamp": datetime.now().isoformat(),
        })
    except Exception as e:
        print(f"Ошибка: {e}")
        return jsonify({"success": False, "error": str(e)}), 500


# ─── Запуск ──────────────────────────────────────────────────────

if __name__ == "__main__":
    print(f"\n🚀 MCP Research Client HTTP сервер на порту {PORT}")
    print(f"   POST http://localhost:{PORT}/research")
    print(f"   GET  http://localhost:{PORT}/health")
    if WEBHOOK_API_KEY:
        print("   🔐 Авторизация включена (X-Api-Key header)")

    app.run(host="0.0.0.0", port=PORT, debug=False)
