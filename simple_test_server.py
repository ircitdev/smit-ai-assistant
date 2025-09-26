#!/usr/bin/env python3
"""
Простой тестовый HTTP сервер для демонстрации SMITAI API
"""

import asyncio
import json
from datetime import datetime
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from typing import Dict, Any
import uvicorn

# Создаем приложение FastAPI
app = FastAPI(
    title="SMITAI Test API",
    description="Тестовый API сервер для демонстрации SMITAI",
    version="1.0.0"
)

# Настройка CORS для фронтенда
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Модели данных
class TestRequest(BaseModel):
    address: str

class CRMTestRequest(BaseModel):
    phone: str
    name: str
    address: str

# Статус сервера
@app.get("/health")
async def health():
    return {"status": "ok", "timestamp": datetime.now().isoformat()}

@app.get("/")
async def root():
    return {"message": "SMITAI Test API Server", "endpoints": [
        "/health",
        "/test/billing/{phone}",
        "/test/coverage",
        "/test/crm"
    ]}

# Тестирование биллинга
@app.get("/test/billing/{phone}")
async def test_billing(phone: str):
    """Тест системы биллинга"""

    # Симуляция данных
    if phone == "+79371944417":
        return {
            "phone": phone,
            "found": True,
            "balance": "150.00 ₽",
            "tariff": "Безлимит 500",
            "status": "Активен",
            "contract": "12345",
            "address": "г. Москва, ул. Тестовая, д. 1",
            "readable": f"Клиент {phone} найден. Баланс: 150.00 ₽, тариф: Безлимит 500"
        }
    else:
        return {
            "phone": phone,
            "found": False,
            "readable": f"По номеру {phone} не найдено информации в биллинге или системе."
        }

# Тестирование покрытия
@app.post("/test/coverage")
async def test_coverage(request: TestRequest):
    """Тест проверки покрытия"""

    address = request.address.lower()

    if "москва" in address or "тверская" in address:
        return {
            "address": request.address,
            "covered": True,
            "speeds": ["100 Мбит/с", "500 Мбит/с", "1 Гбит/с"],
            "tariffs": ["Базовый 100", "Стандарт 500", "Премиум 1000"],
            "readable": f"Адрес {request.address} входит в зону покрытия. Доступны скорости до 1 Гбит/с"
        }
    else:
        return {
            "address": request.address,
            "covered": False,
            "readable": f"К сожалению, адрес {request.address} не входит в зону нашего покрытия"
        }

# Тестирование CRM
@app.post("/test/crm")
async def test_crm(request: CRMTestRequest):
    """Тест создания лида в CRM"""

    return {
        "status": "created",
        "lead_id": f"LEAD_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
        "phone": request.phone,
        "name": request.name,
        "address": request.address,
        "pipeline": "B2C",
        "stage": "NEW",
        "readable": f"Создан новый лид для {request.name} ({request.phone})"
    }

# Информация о сервере
@app.get("/info")
async def server_info():
    return {
        "server": "SMITAI Test API",
        "version": "1.0.0",
        "timestamp": datetime.now().isoformat(),
        "endpoints": {
            "/health": "Проверка состояния сервера",
            "/test/billing/{phone}": "Тест биллинга по номеру телефона",
            "/test/coverage": "Тест проверки покрытия по адресу",
            "/test/crm": "Тест создания лида в CRM"
        }
    }

if __name__ == "__main__":
    print("[server] Запуск SMITAI Test API Server...")
    print("[server] Server: http://127.0.0.1:8804")
    print("[server] Docs: http://127.0.0.1:8804/docs")

    uvicorn.run(
        "simple_test_server:app",
        host="127.0.0.1",
        port=8804,
        reload=False,
        log_level="info"
    )