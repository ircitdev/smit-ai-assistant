#!/usr/bin/env python3
"""
Прямое тестирование SMITAI агента без HTTP API
"""

import asyncio
import os
from dotenv import load_dotenv

# Загружаем переменные окружения
load_dotenv()

# Настраиваем Parlant environment
os.environ.setdefault("PARLANT_MODE", "embedded")
os.environ.setdefault("PARLANT_TOOLS_HOST", "127.0.0.1")
os.environ.setdefault("PARLANT_TOOLS_PORT", "8821")  # Избегаем конфликта с 8820

import parlant.sdk as p

# Импортируем все инструменты
from tools_common import *

# Импортируем все сценарии
from scenario_entry import register_entry
from scenario_new_client import register_new_client
from scenario_support import register_support
from scenario_debt import register_debt
from scenario_blocked_promise import register_blocked_promise

AGENT_NAME = "SMITAI"

async def create_smitai_agent(server):
    """Создает агента SMITAI"""
    print(f"[test] Создание агента {AGENT_NAME}...")

    existing_agents = []
    try:
        if hasattr(server, 'list_agents'):
            existing_agents = await server.list_agents()
    except:
        pass

    agent = None
    for a in existing_agents:
        if getattr(a, 'name', '') == AGENT_NAME:
            agent = a
            print(f"[test] Агент {AGENT_NAME} уже существует: {agent.id}")
            break

    if not agent:
        print(f"[test] Создаем нового агента {AGENT_NAME}...")
        agent = await server.create_agent(
            name=AGENT_NAME,
            description="Ассистент интернет-провайдера СМИТ для обработки звонков клиентов"
        )
        print(f"[test] Создан агент: {agent.id}")

    print(f"[test] Регистрация сценариев и инструментов...")

    # Регистрируем все сценарии
    await register_entry(agent)
    await register_new_client(agent)
    await register_support(agent)
    await register_debt(agent)
    await register_blocked_promise(agent)

    print(f"[test] Агент {AGENT_NAME} готов!")
    return agent

async def test_smitai():
    """Тестируем SMITAI агента"""
    print("[test] Запуск прямого теста SMITAI...")

    async with p.Server() as server:
        # Создаем агента
        agent = await create_smitai_agent(server)

        # Создаем сессию
        session = await agent.create_session(
            customer_id="test_user_direct"
        )
        print(f"[test] Создана сессия: {session.id}")

        # Тестовые сообщения
        test_messages = [
            "Здравствуйте, мой номер +79123456789",
            "Хочу подключить интернет",
            "Не работает интернет",
            "Хочу оформить обещанный платеж"
        ]

        for i, message in enumerate(test_messages, 1):
            print(f"\n[test] Тест {i}/4: {message}")
            print("-" * 50)

            try:
                # Отправляем сообщение
                response = await session.send_message(message)

                # Показываем ответ
                if hasattr(response, 'content'):
                    print(f"[response] {response.content}")
                else:
                    print(f"[response] {response}")

            except Exception as e:
                print(f"[error] Ошибка при отправке сообщения: {e}")
                import traceback
                traceback.print_exc()

        print(f"\n[test] Тестирование завершено!")

if __name__ == "__main__":
    asyncio.run(test_smitai())