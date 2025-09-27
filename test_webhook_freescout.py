#!/usr/bin/env python3
# test_webhook_freescout.py
# Тестовый webhook сервер для проверки FreeScout интеграции

import json
import hmac
import hashlib
from fastapi import FastAPI, Request, HTTPException
import uvicorn
from datetime import datetime

app = FastAPI(title="SMITAI FreeScout Webhooks Test Server")

# Webhook secret из .env
WEBHOOK_SECRET = "0c0decd6538a08bb6e9befa2e5fd9b1e"

def verify_signature(raw_body: bytes, signature: str) -> bool:
    """Проверка подписи webhook"""
    if not WEBHOOK_SECRET or not signature:
        return True  # для тестирования

    digest = hmac.new(WEBHOOK_SECRET.encode("utf-8"), raw_body, hashlib.sha256).hexdigest()
    if signature.startswith("sha256="):
        signature = signature.split("=", 1)[1]
    return hmac.compare_digest(digest, signature)

@app.get("/")
async def root():
    return {
        "service": "SMIT AI FreeScout Webhook Test Server",
        "status": "running",
        "timestamp": datetime.now().isoformat(),
        "endpoints": ["/webhooks/freescout"]
    }

@app.get("/webhooks/freescout")
async def webhook_get():
    return {
        "method": "GET",
        "message": "FreeScout webhook endpoint готов",
        "expected_method": "POST"
    }

@app.post("/webhooks/freescout")
async def freescout_webhook(request: Request):
    """Обработчик FreeScout webhook"""
    try:
        # Получаем данные
        raw_body = await request.body()
        signature = request.headers.get("X-Hub-Signature-256") or request.headers.get("X-Freescout-Signature")

        print(f"\n=== FREESCOUT WEBHOOK RECEIVED ===")
        print(f"Timestamp: {datetime.now()}")
        print(f"Headers: {dict(request.headers)}")
        print(f"Signature: {signature}")
        print(f"Body length: {len(raw_body)}")

        # Проверяем подпись (для теста пропускаем)
        # if not verify_signature(raw_body, signature):
        #     raise HTTPException(status_code=401, detail="Invalid signature")

        # Парсим JSON
        try:
            data = json.loads(raw_body.decode('utf-8'))
            print(f"JSON Data: {json.dumps(data, indent=2, ensure_ascii=False)}")
        except Exception as e:
            print(f"JSON Parse Error: {e}")
            data = {"error": "Failed to parse JSON", "raw": raw_body.decode('utf-8', errors='ignore')}

        # Определяем тип события
        event_type = data.get('type', 'unknown')
        print(f"Event Type: {event_type}")

        # Обрабатываем различные типы событий
        if event_type == "conversation.created":
            print("✅ Новое обращение создано в FreeScout")
        elif event_type == "conversation.updated":
            print("🔄 Обращение обновлено в FreeScout")
        elif event_type == "thread.created":
            print("💬 Новое сообщение в обращении")
        elif event_type == "customer.created":
            print("👤 Новый клиент создан")
        else:
            print(f"ℹ️  Неизвестный тип события: {event_type}")

        print("=" * 50)

        return {
            "success": True,
            "message": "Webhook обработан успешно",
            "event_type": event_type,
            "timestamp": datetime.now().isoformat()
        }

    except Exception as e:
        print(f"❌ Ошибка обработки webhook: {e}")
        return {
            "success": False,
            "error": str(e),
            "timestamp": datetime.now().isoformat()
        }

if __name__ == "__main__":
    print("🚀 Запуск тестового FreeScout webhook сервера...")
    print("📡 URL: http://127.0.0.1:8819/webhooks/freescout")
    print("🔑 Secret: 0c0decd6538a08bb6e9befa2e5fd9b1e")
    print("✅ Готов к приему webhook событий от FreeScout\n")

    uvicorn.run(app, host="0.0.0.0", port=8819, log_level="info")