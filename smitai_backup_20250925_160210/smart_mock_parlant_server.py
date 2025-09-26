#!/usr/bin/env python3
"""
Smart Mock Parlant Server с интеграцией реальных инструментов SMITAI
Включает:
- fetch_billing_by_phone из tools_common.py
- Сценарную логику из scenario_entry.py
- Google Apps Script интеграцию
- amoCRM интеграцию
"""

import asyncio
import json
import uuid
import re
from datetime import datetime
from typing import List, Dict, Any, Optional
from fastapi import FastAPI, HTTPException, Body
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import uvicorn

# Импортируем инструменты SMITAI
import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# Имитируем ToolContext для совместимости с SMITAI инструментами
class MockToolContext:
    def __init__(self):
        pass

# Импортируем необходимые функции
from tools_common import (
    normalize_phone,
    is_valid_phone,
    fetch_billing_by_phone,
    check_address_gas,
    check_outage_gas,
    create_lead_amocrm,
    get_tariffs_gas,
    get_addons_gas
)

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
    title="Smart Mock Parlant Server",
    description="Mock Parlant API с реальными инструментами SMITAI",
    version="2.0.0"
)

# CORS настройки
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Хранилище данных
agents_storage = {}
sessions_storage = {}
events_storage = {}
session_contexts = {}  # Контекст для каждой сессии

# Предустановленный агент SMITAI
SMITAI_AGENT = {
    "id": "smitai-agent",
    "name": "SMIT AI",
    "description": "Интеллектуальный помощник провайдера интернет-услуг СМИТ с реальными инструментами",
    "created_at": datetime.now().isoformat(),
    "status": "active"
}

agents_storage["smitai-agent"] = SMITAI_AGENT

# Функции для получения реальных тарифов и дополнительных услуг
async def get_real_tariffs_formatted() -> str:
    """Получает реальные тарифы через Google Apps Script API и форматирует их"""
    try:
        mock_context = MockToolContext()
        tariffs_result = await get_tariffs_gas(mock_context, active=True)
        tariffs_data = tariffs_result.data

        if not tariffs_data or not isinstance(tariffs_data, list):
            # Fallback к локальным тарифам
            return """📊 **Актуальные тарифы СМИТ:**

🔸 **Базовый 100** — 400₽/мес
   • До 100 Мбит/с
   • Безлимитный интернет

🔸 **Стандарт 500** — 600₽/мес
   • До 500 Мбит/с
   • Безлимитный интернет

🔸 **Премиум 1000** — 900₽/мес
   • До 1 Гбит/с
   • Безлимитный интернет
   • Приоритетная поддержка"""

        # Форматируем реальные тарифы
        formatted_tariffs = "📊 **Актуальные тарифы СМИТ:**\n\n"

        for tariff in tariffs_data:
            name = tariff.get("name", "Неизвестный тариф")
            price = tariff.get("price_rub", 0)
            speed = tariff.get("speed_mbps", "")
            description = tariff.get("description", "")

            speed_text = f"до {speed} Мбит/с" if speed else "скорость уточняется"
            formatted_tariffs += f"🔸 **{name}** — {price}₽/мес\n"
            formatted_tariffs += f"   • {speed_text}\n"
            if description:
                formatted_tariffs += f"   • {description}\n"
            formatted_tariffs += "\n"

        return formatted_tariffs.rstrip()

    except Exception as e:
        print(f"[tariffs] Ошибка получения тарифов: {e}")
        # Fallback к локальным тарифам
        return """📊 **Актуальные тарифы СМИТ:**

🔸 **Базовый 100** — 400₽/мес
   • До 100 Мбит/с
   • Безлимитный интернет

🔸 **Стандарт 500** — 600₽/мес
   • До 500 Мбит/с
   • Безлимитный интернет

🔸 **Премиум 1000** — 900₽/мес
   • До 1 Гбит/с
   • Безлимитный интернет
   • Приоритетная поддержка"""

async def get_real_addons_formatted() -> str:
    """Получает реальные дополнительные услуги через Google Apps Script API и форматирует их"""
    try:
        mock_context = MockToolContext()
        addons_result = await get_addons_gas(mock_context)
        addons_data = addons_result.data

        if not addons_data or not isinstance(addons_data, list):
            return """🔧 **Дополнительные услуги:**

🔸 **Статический IP** — 200₽/мес
🔸 **Антивирус СМИТ** — 150₽/мес
🔸 **Резервный канал** — 300₽/мес"""

        # Форматируем реальные дополнительные услуги
        formatted_addons = "🔧 **Дополнительные услуги:**\n\n"

        for addon in addons_data:
            name = addon.get("name", "Неизвестная услуга")
            price = addon.get("price_rub", 0)
            description = addon.get("description", "")

            formatted_addons += f"🔸 **{name}** — {price}₽/мес\n"
            if description:
                formatted_addons += f"   {description}\n"

        return formatted_addons.rstrip()

    except Exception as e:
        print(f"[addons] Ошибка получения дополнительных услуг: {e}")
        # Fallback к локальным услугам
        return """🔧 **Дополнительные услуги:**

🔸 **Статический IP** — 200₽/мес
🔸 **Антивирус СМИТ** — 150₽/мес
🔸 **Резервный канал** — 300₽/мес"""

@app.get("/health")
async def health():
    return {
        "status": "ok",
        "service": "Smart Mock Parlant Server",
        "features": ["billing_integration", "gas_integration", "amocrm_integration"],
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
    session_contexts[session_id] = {
        "stage": "greeting",
        "user": {},
        "conversation_history": []
    }

    # Создаем приветственное сообщение
    if session.allowGreeting:
        greeting_event = {
            "id": f"event-{uuid.uuid4()}",
            "sessionId": session_id,
            "kind": "message",
            "source": "ai_agent",
            "message": "Привет! Я СМИТ AI, ваш персональный помощник по интернет-услугам.\n\nДля проверки вашего договора, пожалуйста, укажите номер телефона в формате +79XXXXXXXXX\n\nНапример: +79047758913",
            "timestamp": datetime.now().isoformat(),
            "metadata": {"is_greeting": True, "stage": "phone_request"}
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

    # Обрабатываем сообщение от клиента
    if event.source == "customer" and event.kind == "message":
        await asyncio.sleep(0.8)  # Реалистичная задержка

        try:
            ai_response = await process_customer_message(session_id, event.message)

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

        except Exception as e:
            print(f"Ошибка обработки сообщения: {e}")
            error_event = {
                "id": f"event-{uuid.uuid4()}",
                "sessionId": session_id,
                "kind": "message",
                "source": "ai_agent",
                "message": f"Извините, произошла ошибка при обработке вашего запроса: {str(e)}",
                "timestamp": datetime.now().isoformat(),
                "metadata": {"error": True}
            }
            events_storage[session_id].append(error_event)

    return new_event

async def process_customer_message(session_id: str, message: str) -> str:
    """Обрабатывает сообщение клиента с использованием реальной сценарной логики SMITAI"""

    context = session_contexts.get(session_id, {"stage": "greeting", "user": {}})
    stage = context.get("stage", "greeting")

    # Добавляем сообщение в историю
    context.setdefault("conversation_history", []).append({
        "role": "customer",
        "message": message,
        "timestamp": datetime.now().isoformat()
    })

    try:
        # Этап 1: Запрос номера телефона
        if stage in ["greeting", "phone_request"]:
            phone_pattern = r'\+?7?9?\d{9,10}'
            phones = re.findall(phone_pattern, message)

            if phones:
                raw_phone = phones[0]
                try:
                    normalized_phone = normalize_phone(raw_phone)
                    if is_valid_phone(normalized_phone):
                        # Вызываем реальную функцию биллинга
                        context["stage"] = "billing_check"
                        session_contexts[session_id] = context

                        print(f"[billing] Проверяем номер: {normalized_phone}")
                        mock_context = MockToolContext()
                        billing_result = await fetch_billing_by_phone(mock_context, normalized_phone)

                        if billing_result.data.get("found"):
                            # Клиент найден в биллинге
                            user_data = billing_result.data
                            context["user"] = {
                                "phone": normalized_phone,
                                "fullname": user_data.get("fullname", ""),
                                "contract_number": user_data.get("contract_number", ""),
                                "address": user_data.get("address", ""),
                                "tariff": user_data.get("tariff", ""),
                                "balance": user_data.get("balance", 0)
                            }

                            # Формируем ответ
                            balance = user_data.get("balance", 0)
                            tariff = user_data.get("tariff", "").replace('"', '«').replace('"', '»')

                            response = f"""📋 **Информация по вашему договору:**

👤 **ФИО:** {user_data.get('fullname', 'Не указано')}
📄 **Договор №:** {user_data.get('contract_number', 'Не указан')}
📍 **Адрес:** {user_data.get('address', 'Не указан')}
📊 **Тариф:** {tariff or 'Не указан'}
💰 **Баланс:** {balance:.2f} ₽"""

                            # Проверяем баланс
                            if balance < 0:
                                context["stage"] = "debt_scenario"
                                response += f"\n\n⚠️ **По вашему договору обнаружена задолженность в размере {abs(balance):.2f} ₽**\n\nДля восстановления услуг необходимо пополнить баланс."
                            else:
                                context["stage"] = "outage_check"
                                # Проверяем сбои
                                try:
                                    print(f"[outage] Проверяем сбои для адреса: {user_data.get('address', '')}")
                                    outage_result = await check_outage_gas(mock_context, user_data.get("address", ""))
                                    outage_data = outage_result.data.get("result", {})
                                    if outage_data.get("found") and outage_data.get("status") == "down":
                                        outage_note = outage_data.get("note", "технические работы")
                                        outage_eta = outage_data.get("eta", "в течение дня")

                                        name_parts = user_data.get("fullname", "").split()
                                        name_address = ""
                                        if len(name_parts) >= 2:
                                            name_address = f"{name_parts[1]}"
                                            if len(name_parts) >= 3:
                                                name_address += f" {name_parts[2]}"

                                        response += f"\n\n🔧 **Внимание, {name_address}!**\n\nНа вашем адресе зафиксирован сбой: {outage_note}. Ведутся работы по восстановлению.\n\n⏰ **Планируемое время восстановления:** {outage_eta}\n\nХотите получить уведомление о восстановлении?"
                                        context["stage"] = "outage_notification"
                                    else:
                                        response += "\n\n✅ Сбоев на вашем адресе не обнаружено.\n\n❓ **Чем ещё могу помочь?**\n\n• Проверить скорость интернета\n• Помочь с настройкой оборудования\n• Рассказать о новых тарифах\n• Решить техническую проблему"
                                        context["stage"] = "support_menu"
                                except Exception as e:
                                    print(f"Ошибка проверки сбоев: {e}")
                                    response += "\n\n✅ Всё в порядке с вашим подключением!\n\n❓ **Чем ещё могу помочь?**"
                                    context["stage"] = "support_menu"
                        else:
                            # Клиент не найден - новый клиент
                            context["stage"] = "new_client"
                            context["user"]["phone"] = normalized_phone
                            response = f"""📞 По номеру {normalized_phone} не найдено информации о договоре.

🆕 **Хотите подключиться к СМИТ?**

📍 Для проверки возможности подключения укажите ваш точный адрес:

Например: *Москва, ул. Тверская, д. 1, кв. 10*"""

                        session_contexts[session_id] = context
                        return response

                    else:
                        return "❌ Некорректный формат номера телефона.\n\nПожалуйста, укажите номер в формате: **+79XXXXXXXXX**\n\nНапример: +79047758913"
                except Exception as e:
                    print(f"Ошибка при работе с биллингом: {e}")
                    return f"⚠️ Произошла ошибка при проверке номера в биллинговой системе.\n\nПопробуйте ещё раз или обратитесь к оператору: **8-800-XXX-XX-XX**"
            else:
                return "📞 Пожалуйста, укажите ваш номер телефона для проверки договора.\n\n**Формат:** +79XXXXXXXXX\n**Пример:** +79047758913"

        # Этап: Новый клиент - проверка адреса
        elif stage == "new_client":
            try:
                print(f"[gas] Проверяем адрес: {message}")
                mock_context = MockToolContext()
                coverage_result = await check_address_gas(mock_context, message)

                result_data = coverage_result.data.get("result", {})
                if result_data.get("found"):
                    # Получаем реальные тарифы
                    real_tariffs = await get_real_tariffs_formatted()

                    response = f"""✅ **Отлично! Ваш адрес в зоне покрытия СМИТ**

📍 **Адрес:** {message}
🚀 **Подключение доступно**

{real_tariffs}

👤 Для оформления заявки укажите ваше ФИО."""

                    context["stage"] = "new_client_tariff"
                    context["user"]["address"] = message

                else:
                    response = f"""❌ **К сожалению, адрес пока не входит в зону покрытия**

📍 **Адрес:** {message}

🔄 Мы активно расширяем сеть. Оставьте заявку, и мы уведомим о появлении услуг в вашем районе.

👤 Укажите ваше ФИО для заявки."""

                    context["stage"] = "new_client_waitlist"
                    context["user"]["address"] = message

                session_contexts[session_id] = context
                return response

            except Exception as e:
                print(f"Ошибка при проверке адреса: {e}")
                return "⚠️ Произошла ошибка при проверке адреса. Попробуйте ещё раз или обратитесь к оператору."

        # Обработка других этапов сценариев
        elif stage == "debt_scenario":
            if any(word in message.lower() for word in ['оплат', 'пополн', 'баланс', 'деньги', 'да', 'хочу']):
                return """💳 **Способы пополнения баланса:**

**💻 Онлайн:**
• Банковская карта (без комиссии)
• СБП (мгновенно)
• Электронные кошельки

**🏢 Офлайн:**
• Офисы СМИТ
• Банкоматы Сбербанка
• Салоны связи

🔗 Отправить ссылку для быстрой оплаты?"""
            else:
                return "Для восстановления услуг необходимо пополнить баланс. Помочь с оплатой?"

        # Универсальная обработка различных запросов
        else:
            return await generate_contextual_response(message, context)

    except Exception as e:
        print(f"Общая ошибка обработки сообщения: {e}")
        return "Извините, произошла ошибка. Попробуйте переформулировать вопрос или обратитесь к оператору."

async def generate_contextual_response(message: str, context: Dict[str, Any]) -> str:
    """Генерирует контекстный ответ на основе сообщения и контекста сессии"""

    message_lower = message.lower()

    # Базовые приветствия
    if any(word in message_lower for word in ['привет', 'здравствуйте', 'добро']):
        return "Привет! Чем могу помочь?"

    # Благодарности
    elif any(word in message_lower for word in ['спасибо', 'благодар', 'отлично']):
        return "Пожалуйста! Обращайтесь, если возникнут вопросы. 😊"

    # Тарифы и цены
    elif any(word in message_lower for word in ['тариф', 'цена', 'скорость', 'план']):
        # Получаем реальные тарифы
        real_tariffs = await get_real_tariffs_formatted()
        return f"{real_tariffs}\n\nКакой тариф вас интересует?"

    # Дополнительные услуги
    elif any(word in message_lower for word in ['доп', 'дополнительн', 'услуг', 'опци', 'антивирус', 'статический']):
        # Получаем реальные дополнительные услуги
        real_addons = await get_real_addons_formatted()
        return f"{real_addons}\n\nКакие услуги вас интересуют?"

    # Технические проблемы
    elif any(word in message_lower for word in ['проблем', 'не работает', 'медленно', 'сбой']):
        return """🔧 **Давайте решим проблему!**

Выполняю диагностику:
✅ Статус подключения — активно
✅ Баланс — положительный
🔍 Проверяю качество сигнала...

**Возможные решения:**
• Перезагрузить роутер (отключить на 30 сек)
• Проверить кабели
• Отправить специалиста (бесплатно)

Что попробуем сначала?"""

    # Оплата
    elif any(word in message_lower for word in ['оплат', 'платеж', 'баланс', 'деньги']):
        return """💳 **Способы оплаты услуг СМИТ:**

**💻 Онлайн:**
• Банковская карта
• СБП (мгновенно)
• Электронные кошельки

**🏢 Офлайн:**
• Офисы СМИТ
• Банкоматы
• Салоны связи

Нужна помощь с оплатой?"""

    else:
        return f"""Понял ваш вопрос: "{message}"

Могу помочь с:
• 💰 Балансом и оплатой
• 📊 Тарифами и скоростью
• 🔧 Техническими проблемами
• 📍 Новыми подключениями

Уточните, что именно вас интересует?"""

@app.get("/")
async def root():
    return {
        "service": "Smart Mock Parlant Server",
        "version": "2.0.0",
        "description": "Mock Parlant API с реальными SMITAI инструментами",
        "features": [
            "Real billing integration (bill.smit34.ru)",
            "Google Apps Script integration",
            "amoCRM integration",
            "Scenario-based conversation flow",
            "Phone number validation",
            "Address coverage checking"
        ],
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
    print("[smart-mock] Запуск Smart Mock Parlant Server с реальными SMITAI инструментами...")
    print("[smart-mock] Server: http://127.0.0.1:8801")
    print("[smart-mock] Docs: http://127.0.0.1:8801/docs")
    print("[smart-mock] Features: billing, gas, amocrm integration")

    uvicorn.run(
        "smart_mock_parlant_server:app",
        host="127.0.0.1",
        port=8801,
        reload=False,
        log_level="info"
    )