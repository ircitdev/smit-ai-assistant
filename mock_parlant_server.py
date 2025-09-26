#!/usr/bin/env python3
"""
Mock Parlant Server для тестирования parlant-chat-react
Эмулирует основные API endpoints Parlant для демонстрации чата
"""

import asyncio
import json
import uuid
from datetime import datetime
from typing import List, Dict, Any, Optional
from fastapi import FastAPI, HTTPException, Body
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import uvicorn

# Модели данных
class AgentCreation(BaseModel):
    name: str
    description: str

class SessionCreation(BaseModel):
    agentId: str
    customerId: Optional[str] = None
    title: Optional[str] = None
    allowGreeting: Optional[bool] = True

class EventCreation(BaseModel):
    kind: str
    message: str
    source: str = "customer"

# Создаем приложение
app = FastAPI(
    title="Mock Parlant Server",
    description="Эмуляция Parlant API для тестирования SMITAI чата",
    version="1.0.0"
)

# CORS настройки
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Хранилище данных в памяти
agents_storage = {}
sessions_storage = {}
events_storage = {}

# Предустановленный агент SMITAI
SMITAI_AGENT = {
    "id": "smitai-agent",
    "name": "SMIT AI",
    "description": "Интеллектуальный помощник провайдера интернет-услуг СМИТ",
    "created_at": datetime.now().isoformat(),
    "status": "active"
}

agents_storage["smitai-agent"] = SMITAI_AGENT

@app.get("/health")
async def health():
    return {
        "status": "ok",
        "service": "Mock Parlant Server",
        "timestamp": datetime.now().isoformat()
    }

@app.get("/agents")
async def list_agents():
    return list(agents_storage.values())

@app.post("/agents")
async def create_agent(agent: AgentCreation):
    agent_id = f"agent-{uuid.uuid4()}"
    new_agent = {
        "id": agent_id,
        "name": agent.name,
        "description": agent.description,
        "created_at": datetime.now().isoformat(),
        "status": "active"
    }
    agents_storage[agent_id] = new_agent
    return new_agent

@app.get("/agents/{agent_id}")
async def get_agent(agent_id: str):
    if agent_id not in agents_storage:
        raise HTTPException(status_code=404, detail="Agent not found")
    return agents_storage[agent_id]

@app.get("/sessions")
async def list_sessions(agent_id: str = None, customer_id: str = None):
    sessions = list(sessions_storage.values())

    if agent_id:
        sessions = [s for s in sessions if s.get("agentId") == agent_id]

    if customer_id:
        sessions = [s for s in sessions if s.get("customerId") == customer_id]

    return sessions

@app.post("/sessions")
async def create_session(session: SessionCreation):
    # Проверяем что агент существует
    if session.agentId not in agents_storage:
        raise HTTPException(status_code=404, detail=f"Agent {session.agentId} not found")

    session_id = f"session-{uuid.uuid4()}"

    new_session = {
        "id": session_id,
        "agentId": session.agentId,
        "customerId": session.customerId or f"customer-{uuid.uuid4()}",
        "title": session.title or f"Session {session_id[:8]}",
        "created_at": datetime.now().isoformat(),
        "status": "active",
        "allowGreeting": session.allowGreeting
    }

    sessions_storage[session_id] = new_session

    # Если разрешено приветствие, создаем приветственное сообщение
    if session.allowGreeting:
        greeting_event = {
            "id": f"event-{uuid.uuid4()}",
            "sessionId": session_id,
            "kind": "message",
            "source": "ai_agent",
            "message": "Привет! Я СМИТ AI, ваш персональный помощник. Чем могу помочь?",
            "timestamp": datetime.now().isoformat(),
            "metadata": {"is_greeting": True}
        }

        if session_id not in events_storage:
            events_storage[session_id] = []
        events_storage[session_id].append(greeting_event)

    return new_session

@app.get("/sessions/{session_id}")
async def get_session(session_id: str):
    if session_id not in sessions_storage:
        raise HTTPException(status_code=404, detail="Session not found")
    return sessions_storage[session_id]

@app.get("/sessions/{session_id}/events")
async def get_session_events(session_id: str):
    if session_id not in sessions_storage:
        raise HTTPException(status_code=404, detail="Session not found")

    return events_storage.get(session_id, [])

@app.post("/sessions/{session_id}/events")
async def create_session_event(session_id: str, event: EventCreation):
    if session_id not in sessions_storage:
        raise HTTPException(status_code=404, detail="Session not found")

    event_id = f"event-{uuid.uuid4()}"

    new_event = {
        "id": event_id,
        "sessionId": session_id,
        "kind": event.kind,
        "source": event.source,
        "message": event.message,
        "timestamp": datetime.now().isoformat()
    }

    if session_id not in events_storage:
        events_storage[session_id] = []

    events_storage[session_id].append(new_event)

    # Генерируем ответ от AI агента для сообщений от клиента
    if event.source == "customer" and event.kind == "message":
        await asyncio.sleep(0.5)  # Симуляция задержки обработки

        ai_response = generate_ai_response(event.message)

        ai_event = {
            "id": f"event-{uuid.uuid4()}",
            "sessionId": session_id,
            "kind": "message",
            "source": "ai_agent",
            "message": ai_response,
            "timestamp": datetime.now().isoformat(),
            "metadata": {"response_to": event_id}
        }

        events_storage[session_id].append(ai_event)

    return new_event

def generate_ai_response(customer_message: str) -> str:
    """Генерирует ответ AI агента на основе сообщения клиента"""

    message_lower = customer_message.lower()

    # Определяем тип запроса и генерируем соответствующий ответ
    if any(word in message_lower for word in ['баланс', 'счет', 'задолженность', 'деньги']):
        return """🔍 Проверяю ваш баланс...

Ваш текущий баланс: **150.00 ₽**
Тариф: Безлимит 500
Статус: Активен

Следующий платеж до: 15 октября 2025
Сумма к оплате: 500.00 ₽

Хотите пополнить баланс или изменить тариф?"""

    elif any(word in message_lower for word in ['тариф', 'скорость', 'план', 'подключение']):
        return """📊 Доступные тарифы для вашего адреса:

**🚀 Базовый 100** - 400₽/мес
• Скорость: до 100 Мбит/с
• Безлимитный интернет

**⭐ Стандарт 500** - 600₽/мес
• Скорость: до 500 Мбит/с
• Безлимитный интернет

**💎 Премиум 1000** - 900₽/мес
• Скорость: до 1 Гбит/с
• Безлимитный интернет
• Приоритетная техподдержка

Какой тариф вас интересует?"""

    elif any(word in message_lower for word in ['проблема', 'не работает', 'медленно', 'отключился']):
        return """🔧 Давайте решим проблему с интернетом!

Сначала выполним диагностику:
1. ✅ Подключение к вашему роутеру - в норме
2. ✅ Статус вашего подключения - активно
3. 🔍 Проверяю качество сигнала...

Текущая скорость: 95 Мбит/с (норма для тарифа)

Если проблемы продолжаются, могу:
• Отправить специалиста (бесплатно)
• Помочь настроить роутер удаленно
• Проверить другие возможные причины

Что выберете?"""

    elif any(word in message_lower for word in ['оплатить', 'оплата', 'платеж', 'карта']):
        return """💳 Способы оплаты услуг СМИТ:

**Онлайн:**
• Банковская карта (без комиссии)
• СБП (мгновенно)
• Электронные кошельки

**Офлайн:**
• Офисы СМИТ
• Банкоматы Сбербанка
• Салоны связи

🔗 Хотите оплатить прямо сейчас? Могу отправить ссылку для быстрой оплаты."""

    elif any(word in message_lower for word in ['адрес', 'покрытие', 'подключить', 'новый адрес']):
        return """📍 Проверим возможность подключения!

Пожалуйста, укажите ваш точный адрес (улица, дом, квартира).

Например: "Москва, ул. Тверская, д. 1, кв. 10"

После этого я смогу:
• Проверить зону покрытия
• Показать доступные тарифы
• Рассчитать стоимость подключения
• Подобрать оптимальное время для монтажа"""

    elif any(word in message_lower for word in ['спасибо', 'благодар', 'отлично', 'хорошо']):
        return """😊 Пожалуйста! Рад был помочь!

Если у вас еще есть вопросы - всегда к вашим услугам.

📞 Также вы можете:
• Позвонить в техподдержку: 8-800-xxx-xx-xx
• Написать в чат на сайте smit.ru
• Обратиться в ближайший офис

Хорошего дня! 🌟"""

    elif any(word in message_lower for word in ['привет', 'здравствуйте', 'добро']):
        return """👋 Добро пожаловать!

Я СМИТ AI - ваш персональный помощник по всем вопросам интернет-услуг.

Могу помочь с:
• 💰 Проверкой баланса и оплатой
• 📊 Выбором и сменой тарифа
• 🔧 Решением технических проблем
• 📍 Подключением новых адресов
• ❓ Любыми другими вопросами

Что вас интересует?"""

    else:
        return f"""🤔 Понял, что вы спрашиваете о: "{customer_message}"

К сожалению, я пока изучаю этот вопрос. Но могу помочь с:

• **Баланс и оплаты** - проверить счет, пополнить баланс
• **Тарифы** - посмотреть доступные планы, сменить тариф
• **Технические проблемы** - диагностика интернета
• **Новые подключения** - проверить адрес, оформить заявку

Или задайте вопрос по-другому, я постараюсь понять! 😊"""

@app.get("/")
async def root():
    return {
        "service": "Mock Parlant Server",
        "version": "1.0.0",
        "description": "Эмуляция Parlant API для тестирования SMITAI чата",
        "endpoints": {
            "/health": "Статус сервера",
            "/agents": "Управление агентами",
            "/sessions": "Управление сессиями",
            "/sessions/{id}/events": "События в сессиях"
        },
        "agents_count": len(agents_storage),
        "sessions_count": len(sessions_storage),
        "timestamp": datetime.now().isoformat()
    }

if __name__ == "__main__":
    print("[mock] Запуск Mock Parlant Server...")
    print("[mock] Server: http://127.0.0.1:8800")
    print("[mock] Docs: http://127.0.0.1:8800/docs")
    print("[mock] Предустановлен агент SMITAI: smitai-agent")

    uvicorn.run(
        "mock_parlant_server:app",
        host="127.0.0.1",
        port=8800,
        reload=False,
        log_level="info"
    )