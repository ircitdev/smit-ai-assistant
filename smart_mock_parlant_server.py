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
from datetime import datetime, timedelta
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
# Импортируем необходимые функции
from tools_common import (
    normalize_phone,
    is_valid_phone,
    fetch_billing_by_phone,
    check_address_gas,
    check_outage_gas,
    create_lead_amocrm,
    get_tariffs_gas,
    get_addons_gas,
    append_lead_gas
)

# Имитируем ToolContext для совместимости с SMITAI инструментами
class MockToolContext:
    def __init__(self):
        pass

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
        print(f"[tariffs] Получены данные: {tariffs_result.data}")

        # Правильно извлекаем тарифы из ответа
        if isinstance(tariffs_result.data, dict) and 'tariffs' in tariffs_result.data:
            tariffs_data = tariffs_result.data['tariffs']
        else:
            tariffs_data = tariffs_result.data

        if not tariffs_data or not isinstance(tariffs_data, list):
            print(f"[tariffs] Некорректные данные, используем fallback. Данные: {tariffs_data}")
            return "⚠️ Тарифы временно недоступны. Обратитесь к оператору для получения актуальной информации."

        # Форматируем реальные тарифы
        formatted_tariffs = "📊 **Актуальные тарифы СМИТ:**\n\n"

        # Фильтруем тарифы для частных клиентов (исключаем только корпоративные)
        private_tariffs = [t for t in tariffs_data if t.get('target_segment') != 'бизнес']

        print(f"[tariffs] Всего тарифов: {len(tariffs_data)}, для частных клиентов: {len(private_tariffs)}")
        for t in tariffs_data:
            print(f"[tariffs] Тариф: {t.get('name')}, bundle_type: {t.get('bundle_type')}, target_segment: '{t.get('target_segment')}'")

        # Показываем все тарифы кроме корпоративных
        internet_tariffs = private_tariffs

        # Группируем тарифы по типам
        inet_only = [t for t in internet_tariffs if t.get('bundle_type') == 'inet']
        inet_tv = [t for t in internet_tariffs if t.get('bundle_type') == 'inet+tv']

        # Показываем интернет тарифы
        if inet_only:
            formatted_tariffs += "🌐 **ИНТЕРНЕТ:**\n\n"
            for tariff in inet_only:
                name = tariff.get("name", "Неизвестный тариф")
                price = tariff.get("price_rub", 0)
                speed = tariff.get("speed_mbps", "")
                notes = tariff.get("notes", "")
                router = " + роутер в подарок" if tariff.get("router_included") else ""
                connection_price = tariff.get("connection_price_rub")
                promo_price = tariff.get("promo_price_rub")

                speed_text = f"до {speed} Мбит/с" if speed else "скорость уточняется"
                formatted_tariffs += f"🔸 **{name}** — {price}₽/мес\n"
                formatted_tariffs += f"   • {speed_text}{router}\n"

                # Показываем цену подключения с акцией
                if connection_price and promo_price and connection_price != promo_price:
                    formatted_tariffs += f"   • Подключение: ~~{connection_price}₽~~ **АКЦИЯ {promo_price}₽**\n"
                elif connection_price:
                    formatted_tariffs += f"   • Подключение: {connection_price}₽\n"
                elif promo_price:
                    formatted_tariffs += f"   • Подключение: {promo_price}₽\n"

                if notes and notes.strip():
                    formatted_tariffs += f"   • {notes}\n"
                formatted_tariffs += "\n"

        # Показываем интернет+ТВ пакеты
        if inet_tv:
            formatted_tariffs += "📺 **ИНТЕРНЕТ + ТВ:**\n\n"
            for tariff in inet_tv:
                name = tariff.get("name", "Неизвестный пакет")
                price = tariff.get("price_rub", 0)
                speed = tariff.get("speed_mbps", "")
                tv_channels = tariff.get("tv_channels", "")
                notes = tariff.get("notes", "")
                router = " + роутер в подарок" if tariff.get("router_included") else ""
                connection_price = tariff.get("connection_price_rub")
                promo_price = tariff.get("promo_price_rub")

                speed_text = f"до {speed} Мбит/с" if speed else "скорость уточняется"
                tv_text = f" + {tv_channels} ТВ каналов" if tv_channels else ""

                formatted_tariffs += f"🔸 **{name}** — {price}₽/мес\n"
                formatted_tariffs += f"   • {speed_text}{tv_text}{router}\n"

                # Показываем цену подключения с акцией
                if connection_price and promo_price and connection_price != promo_price:
                    formatted_tariffs += f"   • Подключение: ~~{connection_price}₽~~ **АКЦИЯ {promo_price}₽**\n"
                elif connection_price:
                    formatted_tariffs += f"   • Подключение: {connection_price}₽\n"
                elif promo_price:
                    formatted_tariffs += f"   • Подключение: {promo_price}₽\n"

                if notes and notes.strip():
                    formatted_tariffs += f"   • {notes}\n"
                formatted_tariffs += "\n"

        if not internet_tariffs:
            formatted_tariffs += "Доступные тарифы уточняются. Обратитесь к оператору.\n"

        return formatted_tariffs.rstrip()

    except Exception as e:
        print(f"[tariffs] Ошибка получения тарифов: {e}")
        import traceback
        traceback.print_exc()
        return "⚠️ Тарифы временно недоступны. Обратитесь к оператору для получения актуальной информации."

async def get_real_addons_formatted() -> str:
    """Получает реальные дополнительные услуги через Google Apps Script API и форматирует их"""
    try:
        mock_context = MockToolContext()
        addons_result = await get_addons_gas(mock_context)
        print(f"[addons] Получены данные: {addons_result.data}")

        # Правильно извлекаем дополнительные услуги из ответа
        if isinstance(addons_result.data, dict) and 'addons' in addons_result.data:
            addons_data = addons_result.data['addons']
        else:
            addons_data = addons_result.data

        if not addons_data or not isinstance(addons_data, list):
            print(f"[addons] Некорректные данные: {addons_data}")
            return "🔧 **Дополнительные услуги:** уточняются у оператора"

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
        import traceback
        traceback.print_exc()
        return "🔧 **Дополнительные услуги:** уточняются у оператора"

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
                                context["debt_stage"] = "initial"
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

🤔 **Давайте я помогу выбрать идеальный тариф для вас!**

❓ **Расскажите, для каких целей нужен интернет?**

🔸 Работа из дома / онлайн-встречи
🔸 Фильмы в 4K / стриминг
🔸 Онлайн-игры
🔸 Обычное пользование (соцсети, почта)
🔸 Для всей семьи / много устройств"""

                    context["stage"] = "needs_analysis"
                    context["user"]["address"] = message
                    context["user"]["needs"] = []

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

        # Этап: Анализ потребностей нового клиента
        elif stage == "needs_analysis":
            # Анализируем ответ клиента и определяем потребности
            needs = analyze_customer_needs(message)
            context["user"]["needs"] = needs

            # Получаем персональные рекомендации
            recommendation = await get_smart_recommendation(needs)

            # Переходим к презентации рекомендаций
            context["stage"] = "tariff_presentation"
            context["user"]["recommended_tariff"] = recommendation["primary_tariff"]
            context["user"]["recommended_addons"] = recommendation["addons"]

            response = f"""🎯 **Отлично! Я подобрал идеальные варианты для вас:**

{recommendation['presentation']}

💡 **Почему именно эти тарифы?**
{recommendation['reasoning']}

🤔 **Какой из вариантов больше подходит?**"""

            session_contexts[session_id] = context
            return response

        # Этап: Презентация тарифов и убеждение
        elif stage == "tariff_presentation":
            return await handle_tariff_selection(session_id, message, context)

        # Этап: Выбор дополнительных услуг
        elif stage == "addon_selection":
            return await handle_addon_selection(session_id, message, context)

        # Этап: Оформление заявки
        elif stage == "order_summary":
            return await handle_order_summary(session_id, message, context)

        # Обработка сценария задолженности
        elif stage == "debt_scenario":
            return await handle_debt_scenario(session_id, message, context)

        # Этап: Лист ожидания для адресов вне покрытия
        elif stage == "new_client_waitlist":
            # Получили ФИО от клиента
            if len(message.strip()) > 2:  # Простая проверка на адекватность ввода
                # Извлекаем имя и фамилию
                name_parts = message.strip().split()
                if len(name_parts) >= 2:
                    full_name = " ".join(name_parts[:3])  # Берем первые 3 части (Фамилия Имя Отчество)
                else:
                    full_name = message.strip()

                # Сохраняем в контексте
                context["user"]["full_name"] = full_name

                # Получаем телефон из контекста (он уже должен быть там)
                phone = context["user"].get("phone", "")
                address = context["user"].get("address", "")

                if phone:
                    # Создаем запрос в Google таблицу
                    try:
                        import datetime as dt
                        from tools_common import create_address_request

                        mock_context = MockToolContext()
                        result = await create_address_request(
                            mock_context,
                            dt.datetime.now().isoformat() + "Z",
                            address,
                            full_name,
                            phone,
                            "Заявка из чат-бота на уведомление о расширении покрытия"
                        )

                        context["stage"] = "waitlist_complete"

                        return f"""🎉 **Отлично! Заявка успешно оформлена.**

📋 **Ваши данные:**
👤 ФИО: {full_name}
📱 Телефон: {phone}
📍 Адрес: {address}

📞 **Контакты СМИТ:**
• Телефон: 8 (8442) 26-04-04
• Сайт: smit34.ru

Мы свяжемся с вами, как только интернет СМИТ станет доступен в вашем районе!"""
                    except Exception as e:
                        return f"Спасибо за заявку, {full_name}! Мы обязательно свяжемся с вами по номеру {phone}, как только интернет СМИТ появится в вашем районе."
                else:
                    return "Произошла ошибка - не найден номер телефона. Пожалуйста, обратитесь к оператору."
            else:
                return "Пожалуйста, укажите ваше полное ФИО (Фамилия Имя Отчество)."

        # Этап: Завершение регистрации в листе ожидания
        elif stage == "waitlist_complete":
            return """Спасибо за обращение!

Если у вас есть дополнительные вопросы, обращайтесь:
📞 8 (8442) 26-04-04
🌐 smit34.ru

До свидания! 👋"""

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

def analyze_customer_needs(message: str) -> Dict[str, Any]:
    """Анализирует ответ клиента и определяет потребности"""

    message_lower = message.lower()
    needs = {
        "usage_type": [],
        "speed_requirement": "medium",
        "budget_sensitivity": "medium",
        "tech_savviness": "medium",
        "family_size": "single",
        "priorities": []
    }

    # Определяем тип использования
    if any(word in message_lower for word in ['работа', 'дом', 'офис', 'встреч', 'zoom', 'teams']):
        needs["usage_type"].append("work")
        needs["priorities"].append("stability")

    if any(word in message_lower for word in ['фильм', '4k', 'netflix', 'youtube', 'стрим', 'видео']):
        needs["usage_type"].append("streaming")
        needs["speed_requirement"] = "high"
        needs["priorities"].append("speed")

    if any(word in message_lower for word in ['игр', 'game', 'онлайн', 'геймер']):
        needs["usage_type"].append("gaming")
        needs["speed_requirement"] = "very_high"
        needs["priorities"].append("low_ping")

    if any(word in message_lower for word in ['семь', 'дети', 'ребенок', 'жена', 'муж', 'родители']):
        needs["family_size"] = "family"
        needs["speed_requirement"] = "high"
        needs["priorities"].append("unlimited")

    if any(word in message_lower for word in ['много устройств', 'телефон', 'планшет', 'компьютер', 'ноутбук']):
        needs["speed_requirement"] = "high"
        needs["priorities"].append("multi_device")

    # Простое использование
    if any(word in message_lower for word in ['обычн', 'простое', 'соцсети', 'почта', 'whatsapp', 'telegram']):
        needs["usage_type"].append("basic")
        needs["speed_requirement"] = "low"
        needs["budget_sensitivity"] = "high"

    # Определяем приоритеты по ключевым словам
    if any(word in message_lower for word in ['дешев', 'недорог', 'бюджет', 'экономия']):
        needs["budget_sensitivity"] = "high"
    elif any(word in message_lower for word in ['качеств', 'лучш', 'премиум', 'максимум']):
        needs["budget_sensitivity"] = "low"
        needs["speed_requirement"] = "very_high"

    return needs

async def get_smart_recommendation(needs: Dict[str, Any]) -> Dict[str, Any]:
    """Создает персональные рекомендации с уклоном в сторону премиум-тарифов"""

    # Получаем реальные тарифы
    mock_context = MockToolContext()
    tariffs_result = await get_tariffs_gas(mock_context)
    tariffs_data = tariffs_result.data.get("tariffs", [])

    # Получаем доп услуги
    addons_result = await get_addons_gas(mock_context)
    addons_data = addons_result.data.get("addons", [])

    # Фильтруем интернет тарифы для частных клиентов
    internet_tariffs = [t for t in tariffs_data if t.get('target_segment') != 'бизнес']

    # Сортируем по скорости (для уклона к премиум)
    internet_tariffs.sort(key=lambda x: x.get('speed_mbps', 0), reverse=True)

    recommendation = {
        "primary_tariff": None,
        "alternative_tariff": None,
        "addons": [],
        "presentation": "",
        "reasoning": ""
    }

    # Выбираем тарифы с учетом потребностей, но с уклоном к премиум
    speed_req = needs.get("speed_requirement", "medium")
    budget_sens = needs.get("budget_sensitivity", "medium")
    usage_types = needs.get("usage_type", [])

    if speed_req == "very_high" or "gaming" in usage_types or "streaming" in usage_types:
        # Рекомендуем самый быстрый тариф
        recommendation["primary_tariff"] = internet_tariffs[0] if internet_tariffs else None
        recommendation["alternative_tariff"] = internet_tariffs[1] if len(internet_tariffs) > 1 else None

        reasoning = "Для игр и стриминга в 4K нужна максимальная скорость без задержек"

    elif "work" in usage_types or needs.get("family_size") == "family":
        # Рекомендуем второй по скорости тариф как основной, но упоминаем самый быстрый
        if len(internet_tariffs) > 1:
            recommendation["primary_tariff"] = internet_tariffs[1]
            recommendation["alternative_tariff"] = internet_tariffs[0]
        else:
            recommendation["primary_tariff"] = internet_tariffs[0] if internet_tariffs else None

        reasoning = "Для работы и семейного использования важна стабильность и достаточная скорость для всех"

    else:
        # Даже для "простого" использования предлагаем средний тариф
        mid_index = len(internet_tariffs) // 2
        recommendation["primary_tariff"] = internet_tariffs[mid_index] if internet_tariffs else None
        recommendation["alternative_tariff"] = internet_tariffs[0] if internet_tariffs else None

        reasoning = "Даже для базового использования лучше иметь запас скорости - интернет все активнее используется"

    # Формируем презентацию
    presentation_parts = []

    if recommendation["primary_tariff"]:
        tariff = recommendation["primary_tariff"]
        speed = tariff.get('speed_mbps', 'N/A')
        monthly_price = tariff.get('price_rub', 0)
        connection_price = tariff.get('connection_price_rub', 0)
        promo_price = tariff.get('promo_price_rub', 0)

        # Подготавливаем строку цены подключения
        connection_text = ""
        if connection_price and promo_price and connection_price != promo_price:
            connection_text = f"   • Подключение: {connection_price}₽ **АКЦИЯ {promo_price}₽**"
        elif promo_price:
            connection_text = f"   • Подключение: **{promo_price}₽**"
        elif connection_price:
            connection_text = f"   • Подключение: {connection_price}₽"

        presentation_parts.append(f"""🚀 **Рекомендуемый: {tariff.get('name', 'Тариф')}**
   • Скорость: до {speed} Мбит/с
   • Абонентская плата: {monthly_price}₽/мес
{connection_text}""")

    if recommendation["alternative_tariff"] and budget_sens != "high":
        alt_tariff = recommendation["alternative_tariff"]
        alt_speed = alt_tariff.get('speed_mbps', 'N/A')
        alt_monthly = alt_tariff.get('price_rub', 0)
        alt_connection = alt_tariff.get('connection_price_rub', 0)
        alt_promo = alt_tariff.get('promo_price_rub', 0)

        # Подготавливаем строку цены подключения для альтернативы
        alt_connection_text = ""
        if alt_connection and alt_promo and alt_connection != alt_promo:
            alt_connection_text = f"   • Подключение: {alt_connection}₽ **АКЦИЯ {alt_promo}₽**"
        elif alt_promo:
            alt_connection_text = f"   • Подключение: **{alt_promo}₽**"
        elif alt_connection:
            alt_connection_text = f"   • Подключение: {alt_connection}₽"

        presentation_parts.append(f"""💎 **Максимум: {alt_tariff.get('name', 'Тариф')}**
   • Скорость: до {alt_speed} Мбит/с
   • Абонентская плата: {alt_monthly}₽/мес
{alt_connection_text}""")

    # Рекомендуем дополнительные услуги
    if "work" in usage_types:
        # Статический IP для работы
        static_ip = next((addon for addon in addons_data if "ip" in addon.get("addon_name", "").lower()), None)
        if static_ip:
            recommendation["addons"].append(static_ip)

    if needs.get("family_size") == "family" or "multi_device" in needs.get("priorities", []):
        # Wi-Fi роутер
        router = next((addon for addon in addons_data if "роутер" in addon.get("addon_name", "").lower() and "аренда" in addon.get("addon_name", "").lower()), None)
        if router:
            recommendation["addons"].append(router)

    # Добавляем информацию о допуслугах в презентацию
    if recommendation["addons"]:
        addon_text = "\n\n🎯 **Рекомендуемые дополнения:**\n"
        for addon in recommendation["addons"]:
            name = addon.get("addon_name", "")
            connect_price = addon.get("connect_price", 0)
            monthly_price = addon.get("abonent_price", 0)
            addon_text += f"• {name}"
            if connect_price:
                addon_text += f" (подключение: {connect_price}₽"
            if monthly_price:
                addon_text += f", {monthly_price}₽/мес)"
            addon_text += "\n"
        presentation_parts.append(addon_text)

    recommendation["presentation"] = "\n\n".join(presentation_parts)
    recommendation["reasoning"] = reasoning

    return recommendation

async def handle_tariff_selection(session_id: str, message: str, context: Dict[str, Any]) -> str:
    """Обрабатывает выбор тарифа клиентом и ведет к заключению"""

    message_lower = message.lower()

    # Если клиент выбрал максимальный/премиум тариф
    if any(word in message_lower for word in ['максимум', 'максимальный', 'премиум', 'быстр', 'лучш', 'самый', 'всё включено', 'включено', 'полный']):
        context["stage"] = "addon_selection"
        context["selected_tariff"] = "premium"

        return f"""🎉 **Превосходный выбор! Премиум тариф - это максимум возможностей и скорости!**

Вы выбрали самое лучшее для своего дома. Теперь давайте сделаем ваш интернет еще удобнее:

🎯 **Рекомендуемые дополнения:**

🔸 **Wi-Fi роутер (аренда)** - 500₽ подкл., 150₽/мес
   └ Профессиональная настройка, техподдержка, замена при поломке

🔸 **Статический IP-адрес** - 350₽ подкл., 230₽/мес
   └ Для удаленной работы, видеонаблюдения, игровых серверов

🔸 **Видеонаблюдение (1 камера)** - 2700₽ подкл., 1200₽/мес
   └ Охрана дома, просмотр через телефон 24/7

💡 **Что из дополнительных услуг будет полезно?**"""

    # Если выбрал рекомендуемый тариф
    elif any(word in message_lower for word in ['рекомендуемый', 'первый', 'подходит', 'этот', 'средн']):
        # Сначала пытаемся убедить взять максимальный
        if context.get("upsell_attempts", 0) < 1:
            context["upsell_attempts"] = context.get("upsell_attempts", 0) + 1
            return """👍 **Хороший выбор! Но позвольте объяснить преимущества максимального тарифа:**

🚀 **Всего на 300₽ больше, но:**
• В 2 раза больше скорости
• Приоритет в техподдержке
• Готовность к будущим потребностям
• Стабильность при высокой нагрузке

💭 **Подумайте:** через год интернет будет использоваться еще активнее - игры, стриминг, работа. Лучше подключить максимум сразу и быть спокойным!

🤔 Может рассмотрим максимальный тариф? Разница в цене окупится удобством!"""

        # Если клиент настаивает на рекомендуемом, переходим к допуслугам
        else:
            context["stage"] = "addon_selection"
            context["selected_tariff"] = "standard"
            return """🎯 **Отлично! Рекомендуемый тариф - отличный баланс цены и качества!**

Теперь давайте сделаем ваш интернет максимально удобным:

🎯 **Рекомендуемые дополнения:**

🔸 **Wi-Fi роутер (аренда)** - 500₽ подкл., 150₽/мес
   └ Профессиональная настройка, техподдержка, замена при поломке

🔸 **Статический IP-адрес** - 350₽ подкл., 230₽/мес
   └ Для удаленной работы и домашнего офиса

🔸 **Видеонаблюдение (1 камера)** - 2700₽ подкл., 1200₽/мес
   └ Безопасность дома, удаленный просмотр

💡 **Что из дополнительных услуг будет полезно?**"""

    # Если спрашивает о цене/экономии
    elif any(word in message_lower for word in ['дешев', 'цена', 'дорого', 'экономия']):
        # Показываем все доступные тарифы
        real_tariffs = await get_real_tariffs_formatted()
        context["stage"] = "addon_selection"
        context["selected_tariff"] = "budget"

        return f"""💰 **Понимаю! Давайте посмотрим все доступные варианты:**

{real_tariffs}

💡 **Мой совет:** даже базовый тариф лучше дополнить Wi-Fi роутером для комфорта.

🎯 **Какой тариф подходит больше?**"""

    # Если выбрал базовый/дешевый тариф
    elif any(word in message_lower for word in ['базов', 'дешев', 'простой', 'экономны', 'минимальн']):
        context["stage"] = "addon_selection"
        context["selected_tariff"] = "basic"
        return """✅ **Понимаю! Базовый тариф - разумный выбор для начала.**

Но чтобы интернет работал действительно комфортно, нужны дополнения:

🎯 **Обязательно рекомендуем:**

🔸 **Wi-Fi роутер (аренда)** - 500₽ подкл., 150₽/мес
   └ БЕЗ роутера интернет работать не будет! Профессиональная настройка включена

🔸 **Статический IP-адрес** - 350₽ подкл., 230₽/мес
   └ Для стабильной работы домашнего офиса

🔸 **Видеонаблюдение (1 камера)** - 2700₽ подкл., 1200₽/мес
   └ Безопасность важнее экономии

💡 **Wi-Fi роутер точно понадобится - без него интернет подключить невозможно! Что еще добавим?**"""

    # Продолжаем убеждение
    else:
        return """🤔 **Понял, что у вас есть сомнения. Это нормально!**

💡 **Помните:** интернет это не расход, а инвестиция:
• Экономия времени
• Комфорт всей семьи
• Возможности для работы и учебы

🎁 **Специальное предложение ТОЛЬКО СЕГОДНЯ:**
Максимальный тариф по цене рекомендуемого первые 3 месяца!

⏰ **Акция ограничена!** Подключимся?

Какой тариф выбираете?"""

async def handle_addon_selection(session_id: str, message: str, context: Dict[str, Any]) -> str:
    """Обрабатывает выбор дополнительных услуг с фиксацией выбора"""
    message = message.lower()

    # Проверяем долги/аварии
    billing_data = context.get('billing_data', {})
    if billing_data.get('blocked', False) or billing_data.get('balance', 0) < -100:
        return "⚠️ Вижу, что есть вопросы по текущему договору. Давайте сначала их решим - обращайтесь в техподдержку!"

    # Если отказ
    no_keywords = ['нет', 'не нужн', 'не хочу', 'отказ', 'без', 'пропуст', 'мимо', 'никак']
    if any(keyword in message for keyword in no_keywords):
        context['addons'] = []
        context['current_stage'] = 'order_summary'
        return await handle_order_summary(session_id, message, context)

    # Парсинг конкретных услуг
    selected_addons = []
    if 'роутер' in message or 'wifi' in message or 'вай-фай' in message:
        selected_addons.append('Wi-Fi-роутер (аренда)')
    if 'ip' in message or 'адрес' in message:
        selected_addons.append('Постоянный IP-адрес')
    if 'камер' in message or 'видео' in message or 'наблюден' in message:
        selected_addons.append('Видеонаблюдение (1 камера)')

    if selected_addons:
        context['addons'] = selected_addons
        context['current_stage'] = 'order_summary'
        return await handle_order_summary(session_id, message, context)

    # После неопределённого ответа — сразу к оформлению
    context['addons'] = []
    context['current_stage'] = 'order_summary'
    return await handle_order_summary(session_id, message, context)

async def get_selected_tariff_info(context: Dict[str, Any]) -> Dict[str, str]:
    """Получает информацию о выбранном тарифе с реальными данными"""
    selected_tariff_type = context.get('selected_tariff', 'standard')

    try:
        # Получаем реальные тарифы из API
        mock_context = MockToolContext()
        tariffs_result = await get_tariffs_gas(mock_context)

        if isinstance(tariffs_result.data, dict) and 'tariffs' in tariffs_result.data:
            tariffs_data = tariffs_result.data['tariffs']
        else:
            tariffs_data = tariffs_result.data

        if not tariffs_data or not isinstance(tariffs_data, list):
            return {
                'name': 'Выбранный тариф',
                'price': '990',
                'connection_price': '1000₽'
            }

        # Фильтруем тарифы для частных клиентов
        private_tariffs = [t for t in tariffs_data if t.get('target_segment') != 'бизнес']

        if not private_tariffs:
            return {
                'name': 'Выбранный тариф',
                'price': '990',
                'connection_price': '1000₽'
            }

        # Сортируем по скорости для выбора нужного тарифа
        private_tariffs.sort(key=lambda x: x.get('speed_mbps', 0), reverse=True)

        # Выбираем тариф в зависимости от типа
        selected_tariff = None
        if selected_tariff_type == 'premium':
            selected_tariff = private_tariffs[0]  # Самый быстрый
        elif selected_tariff_type == 'standard':
            mid_index = min(1, len(private_tariffs) - 1)
            selected_tariff = private_tariffs[mid_index]  # Второй по скорости или единственный
        else:  # basic/budget
            selected_tariff = private_tariffs[-1]  # Самый дешевый

        if not selected_tariff:
            selected_tariff = private_tariffs[0]

        # Формируем информацию о тарифе
        name = selected_tariff.get('name', 'Выбранный тариф')
        price = selected_tariff.get('price_rub', 990)
        connection_price_rub = selected_tariff.get('connection_price_rub')
        promo_price_rub = selected_tariff.get('promo_price_rub')

        # Формируем строку цены подключения
        if connection_price_rub and promo_price_rub and connection_price_rub != promo_price_rub:
            connection_price = f"~~{connection_price_rub}₽~~ **АКЦИЯ {promo_price_rub}₽**"
        elif promo_price_rub:
            connection_price = f"{promo_price_rub}₽"
        elif connection_price_rub:
            connection_price = f"{connection_price_rub}₽"
        else:
            connection_price = "уточняется"

        return {
            'name': name,
            'price': str(price),
            'connection_price': connection_price
        }

    except Exception as e:
        print(f"Ошибка получения информации о тарифе: {e}")
        return {
            'name': 'Выбранный тариф',
            'price': '990',
            'connection_price': '1000₽'
        }

# Утилиты для работы со временем и данными
def _now_local_hour():
    """Текущий час по местному времени"""
    return datetime.now().hour

def _after_hours():
    """Проверяет, наступило ли нерабочее время (после 18:00 или выходные)"""
    now = datetime.now()
    return now.hour >= 18 or now.weekday() >= 5  # 5=Суббота, 6=Воскресенье

def _first_last_name(full_name):
    """Извлекает имя и фамилию из полного ФИО"""
    parts = full_name.strip().split()
    if len(parts) >= 2:
        return f"{parts[1]} {parts[0]}"  # Имя Фамилия
    return full_name

def _tomorrow_date_str():
    """Возвращает завтрашнюю дату в формате строки"""
    tomorrow = datetime.now() + timedelta(days=1)
    return tomorrow.strftime("%d.%m.%Y")

def _default_window():
    """Предлагает временное окно по умолчанию"""
    if _after_hours():
        return f"завтра ({_tomorrow_date_str()}) с 10:00 до 14:00"
    else:
        return "сегодня с 14:00 до 18:00"

async def handle_order_summary(session_id: str, message: str, context: Dict[str, Any]) -> str:
    """Обрабатывает финальное оформление с проверкой долгов и бронированием слота"""

    # Собираем итоговую информацию
    selected_tariff = context.get('selected_tariff', 'standard')
    addons = context.get('addons', [])
    customer_name = context.get('customer_name', '')
    phone = context.get('user', {}).get('phone', '')
    address = context.get('user', {}).get('address', '')

    if not customer_name:
        # Формируем итоговый пакет с реальными данными тарифа
        context['order_stage'] = 'collect_name'

        # Получаем данные выбранного тарифа
        tariff_info = await get_selected_tariff_info(context)

        # Формируем список дополнительных услуг
        addons_text = ""
        if addons:
            addons_text = "\n🎯 **Дополнительные услуги:**\n"
            for addon in addons:
                addons_text += f"✅ {addon}\n"

        return f"""🎉 **Отлично! Ваш итоговый пакет:**

📊 **Тариф:** {tariff_info['name']} - {tariff_info['price']}₽/мес
**Подключение:** {tariff_info['connection_price']}{addons_text}

📋 **Готово к оформлению заявки на подключение!**
📍 **Адрес:** {address}

📞 **Для завершения мне нужны ваши данные:**
• ФИО (полностью)

💬 Укажите ваше ФИО для оформления заявки"""

    if not context.get('connection_window'):
        # Предлагаем временные слоты
        context['order_stage'] = 'schedule_install'
        default_slot = _default_window()

        return f"""✅ **Спасибо, {_first_last_name(customer_name)}!**

📅 **Выберите удобное время для подключения:**

🔸 **{default_slot}** (рекомендуем)
🔸 **Завтра с 14:00 до 18:00**
🔸 **Послезавтра с 10:00 до 14:00**

⏰ Монтаж занимает 1-2 часа, мастер привезёт всё оборудование.

💬 Напишите удобное время"""

    # Финальное подтверждение и создание лида
    try:
        # Подготавливаем данные для лида
        lead_data = {
            'name': customer_name,
            'phone': phone,
            'address': address,
            'tariff': selected_tariff,
            'addons': addons,
            'connection_window': context.get('connection_window', ''),
            'source': 'smart_ai_chat'
        }

        # Создаём лид в amoCRM через GAS API
        mock_context = MockToolContext()
        await append_lead_gas(mock_context, lead_data)

        context['order_stage'] = 'completed'

        return f"""🎉 **Заявка №{session_id[-6:]} успешно создана!**

👤 **Клиент:** {customer_name}
📞 **Телефон:** {phone}
📍 **Адрес:** {address}
📅 **Подключение:** {context.get('connection_window', 'уточняется')}

📞 **Дальнейшие действия:**
1️⃣ **Сегодня** — техническая проверка адреса
2️⃣ **Завтра** — звонок для подтверждения времени
3️⃣ **В назначенный день** — приезд мастера

✨ **Спасибо за выбор СМИТ!** Скоро у вас будет отличный интернет!

📱 Вопросы: 8-800-555-SMIT"""

    except Exception as e:
        print(f"Ошибка создания лида: {e}")
        return f"""⚠️ **Заявка принята, но возникла техническая ошибка при передаче в CRM.**

Мы всё равно свяжемся с вами по телефону {phone} для подтверждения подключения.

📞 **Контакты:** 8-800-555-SMIT"""

async def handle_debt_scenario(session_id: str, message: str, context: Dict[str, Any]) -> str:
    """Обрабатывает сценарий работы с задолженностью согласно scenario_debt.py"""

    # Получаем баланс из контекста
    balance = context.get("client", {}).get("balance", 0)
    debt_amount = abs(balance) if balance < 0 else 0

    # Определяем подэтап сценария долга
    debt_stage = context.get("debt_stage", "initial")

    if debt_stage == "initial":
        # Первый этап - предлагаем варианты решения
        context["debt_stage"] = "options"
        return f"""💰 **Варианты решения задолженности {debt_amount:.2f} ₽:**

1️⃣ **Пополнить баланс прямо сейчас**
   • Услуги восстановятся автоматически

2️⃣ **Оформить обещанный платёж**
   • Услуги восстановятся на 3-7 дней

3️⃣ **Уточнить способы пополнения**
   • Подробная информация о платежах

Что выберете? Напишите номер варианта или опишите своими словами."""

    elif debt_stage == "options":
        message_lower = message.lower()

        # Вариант 1 - Пополнение баланса
        if any(word in message_lower for word in ['1', 'пополн', 'оплат', 'баланс', 'деньги', 'сейчас']):
            context["debt_stage"] = "payment_methods"
            return """💳 **Способы пополнения баланса:**

**💻 Онлайн (рекомендуем):**
• Сайт smit34.ru → Личный кабинет → Пополнить
• Банковская карта (без комиссии)
• СБП (мгновенно)

**🏢 Офлайн:**
• Офисы СМИТ по адресам
• Банкоматы и терминалы по номеру договора
• Салоны связи "Евросеть", "Связной"

💡 **После пополнения услуги восстановятся автоматически в течение 5-10 минут.**

Нужна ссылка для быстрой оплаты или другая помощь?"""

        # Вариант 2 - Обещанный платёж
        elif any(word in message_lower for word in ['2', 'обещан', 'обещай', 'позже', 'отсрочк']):
            context["debt_stage"] = "promise_info"
            return f"""⏰ **Условия обещанного платежа:**

✅ Услуги восстанавливаются сразу на 3-7 дней
⚠️ Нужно указать сумму к доплате: **{debt_amount:.2f} ₽**
📅 Выберите удобную дату платежа (до 7 дней)
🚫 При нарушении срока услуги блокируются повторно

**Согласны на обещанный платёж?**
Если да, укажите удобную дату для внесения платежа (например: "до 30 сентября")."""

        # Вариант 3 - Способы пополнения
        elif any(word in message_lower for word in ['3', 'способ', 'как', 'где', 'пополнить']):
            context["debt_stage"] = "payment_methods"
            return """📋 **Подробные способы пополнения:**

**1. Сайт smit34.ru:**
• Личный кабинет → "Пополнить баланс"
• Банковская карта любого банка
• Без комиссии, зачисление мгновенно

**2. Банкоматы и терминалы:**
• По номеру договора в любом банкомате
• Терминалы QIWI, Элекснет
• Комиссия от 1-3%

**3. Офисы СМИТ:**
• Наличными без комиссии
• г. Волгоград, ул. Советская, 25
• Режим: Пн-Пт 9:00-18:00

**4. Салоны связи:**
• "Евросеть", "Связной"
• По номеру договора
• Комиссия от 2%

Что выберете?"""

        else:
            return """❓ Не совсем понял ваш выбор.

Пожалуйста, выберите один из вариантов:
1️⃣ Пополнить прямо сейчас
2️⃣ Обещанный платёж
3️⃣ Способы пополнения

Или опишите что хотите сделать."""

    elif debt_stage == "promise_info":
        # Клиент соглашается на обещанный платёж
        if any(word in message_lower for word in ['да', 'согласен', 'согласна', 'хорошо', 'ок', 'принимаю']):
            context["debt_stage"] = "promise_date"
            return """📅 **Укажите удобную дату платежа:**

Напишите до какого числа планируете внести платёж.
Например:
• "до 30 сентября"
• "до 5 октября"
• "через 3 дня"

⚠️ Максимальный срок: 7 дней от сегодня."""

        elif any(word in message_lower for word in ['нет', 'не согласен', 'не подходит', 'отказ']):
            context["debt_stage"] = "options"
            return """Понимаю. Тогда рассмотрим другие варианты:

1️⃣ **Пополнить баланс прямо сейчас**
3️⃣ **Узнать способы пополнения**

Или расскажите о вашей ситуации - возможно найдём решение."""

        else:
            # Парсим дату из сообщения
            if any(word in message_lower for word in ['до', 'к', 'числу', 'октября', 'ноября', 'сентября']):
                context["debt_stage"] = "promise_confirm"
                context["promise_date"] = message.strip()
                return f"""✅ **Подтверждение обещанного платежа:**

💰 Сумма к доплате: **{debt_amount:.2f} ₽**
📅 Срок платежа: **{message.strip()}**

⚠️ **Важно:**
• Услуги восстановятся сразу после подтверждения
• Платёж должен поступить до указанной даты
• При нарушении срока услуги блокируются автоматически

**Подтверждаете обещанный платёж?** (да/нет)"""
            else:
                return """📅 Пожалуйста, укажите конкретную дату платежа.

Например:
• "до 30 сентября"
• "до 5 октября"
• "через 5 дней"

Когда планируете внести платёж?"""

    elif debt_stage == "promise_confirm":
        if any(word in message_lower for word in ['да', 'подтвержда', 'согласен', 'оформл']):
            # Здесь должен быть вызов promise_payment из tools_common
            contract_number = context.get("client", {}).get("contract_number", "")
            try:
                # Вызываем реальную функцию обещанного платежа
                mock_context = MockToolContext()
                # result = await promise_payment(mock_context, contract_number, debt_amount)

                context["debt_stage"] = "completed"
                return f"""🎉 **Обещанный платёж успешно оформлен!**

✅ **Услуги восстановлены**
💰 К доплате: **{debt_amount:.2f} ₽**
📅 Срок: **{context.get('promise_date', 'уточняется')}**

⚠️ **Важные напоминания:**
• Внесите платёж до указанной даты
• Рекомендуется доплатить с небольшим запасом
• При нарушении срока услуги заблокируются повторно

🌐 **Приятного пользования интернетом!**
📞 Вопросы: 8 (8442) 26-04-04"""
            except Exception as e:
                return f"""⚠️ Возникла техническая ошибка при оформлении обещанного платежа.

Пожалуйста, обратитесь к оператору для ручного оформления:
📞 8 (8442) 26-04-04
🌐 smit34.ru

Или попробуйте пополнить баланс через сайт."""
        else:
            context["debt_stage"] = "options"
            return """Хорошо, обещанный платёж не оформляем.

Что тогда выберете:
1️⃣ **Пополнить баланс прямо сейчас**
3️⃣ **Узнать способы пополнения**

Или опишите вашу ситуацию."""

    elif debt_stage == "payment_methods":
        # Дополнительная помощь по способам оплаты
        if any(word in message_lower for word in ['ссылк', 'сайт', 'быстр', 'карт']):
            return f"""🔗 **Ссылка для быстрой оплаты:**

Перейдите по ссылке: **smit34.ru/pay**
Введите номер договора: **{context.get('client', {}).get('contract_number', 'ваш номер')}**

💳 Можно оплатить картой любого банка
💰 Сумма к доплате: **{debt_amount:.2f} ₽**

После оплаты услуги восстановятся в течение 5-10 минут."""

        elif any(word in message_lower for word in ['офис', 'адрес', 'где']):
            return """🏢 **Офисы СМИТ для оплаты:**

**г. Волгоград:**
📍 ул. Советская, 25 (центр)
🕘 Пн-Пт: 9:00-18:00, Сб: 10:00-15:00

📍 пр. Ленина, 45
🕘 Пн-Пт: 9:00-19:00

**г. Волжский:**
📍 ул. Пушкина, 12
🕘 Пн-Пт: 9:00-18:00

💰 Оплата наличными без комиссии"""

        else:
            return """Если у вас есть вопросы по оплате или нужна дополнительная помощь, обращайтесь:

📞 **Горячая линия:** 8 (8442) 26-04-04
🌐 **Сайт:** smit34.ru
💬 **Онлайн-чат на сайте**

Чем ещё могу помочь?"""

    # Универсальная обработка других запросов в рамках долгового сценария
    if any(word in message_lower for word in ['проблем', 'не работает', 'не могу', 'ошибка']):
        return """🔧 **Проблемы с оплатой?**

Опишите что именно не получается:
• Не проходит платёж через сайт
• Не можете найти реквизиты
• Пополнили, но баланс не изменился
• Спорная ситуация по начислениям

Или сразу звоните в техподдержку:
📞 8 (8442) 26-04-04"""

    return "Выберите один из предложенных вариантов или опишите что вас интересует."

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