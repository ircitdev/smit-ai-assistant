# webhooks_freescout.py
# Минимальный FastAPI-приложение для приёма вебхуков FreeScout: /webhooks/freescout
# В .env можно указать FREESCOUT_WEBHOOK_SECRET для проверки подписи (опционально).

from __future__ import annotations
import os
import hmac
import hashlib
from fastapi import FastAPI, Request, HTTPException

app = FastAPI(title="SMITAI FreeScout Webhooks")

WEBHOOK_SECRET = os.getenv("FREESCOUT_WEBHOOK_SECRET") or ""

def _verify_signature(raw_body: bytes, signature: str | None) -> bool:
    if not WEBHOOK_SECRET:
        return True  # проверка отключена
    if not signature:
        return False
    digest = hmac.new(WEBHOOK_SECRET.encode("utf-8"), raw_body, hashlib.sha256).hexdigest()
    # допустим, модуль присылает X-Hub-Signature-256: sha256=<hex>
    if signature.startswith("sha256="):
        signature = signature.split("=", 1)[1]
    return hmac.compare_digest(digest, signature)

@app.post("/webhooks/freescout")
async def freescout_webhook(request: Request):
    raw = await request.body()
    sig = request.headers.get("X-Hub-Signature-256") or request.headers.get("X-Freescout-Signature")
    if not _verify_signature(raw, sig):
        raise HTTPException(status_code=401, detail="invalid signature")

    try:
        data = await request.json()
    except Exception:
        data = {"raw": raw.decode("utf-8", errors="ignore")}

    # Примеры событий (зависят от модуля FreeScout API & Webhooks):
    # - conversation.created / updated
    # - thread.created
    # - customer.created / updated
    # Здесь просто логируем и возвращаем ok.
    print("[webhook] FreeScout:", data)
    return {"ok": True}
