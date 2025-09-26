#!/usr/bin/env python3
"""
Запуск standalone Parlant сервера с загруженным SMITAI агентом
"""

import asyncio
import os
import time
from dotenv import load_dotenv

# Загружаем переменные окружения
load_dotenv()

# Настраиваем Parlant environment
os.environ.setdefault("PARLANT_MODE", "remote")
os.environ.setdefault("PARLANT_BASE_URL", "http://127.0.0.1:8802")
os.environ.setdefault("PARLANT_TOOLS_HOST", "127.0.0.1")
os.environ.setdefault("PARLANT_TOOLS_PORT", "8825")

print(f"[server] PluginServer bind -> {os.getenv('PARLANT_TOOLS_HOST')}:{os.getenv('PARLANT_TOOLS_PORT')}")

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

async def create_smitai_agent(client):
    """Создает агента SMITAI через remote client"""
    print(f"[server] Создание агента {AGENT_NAME}...")

    # Получаем список агентов
    try:
        agents = await client.list_agents()
        print(f"[server] Найдено агентов: {len(agents)}")

        # Ищем существующего SMITAI
        for agent in agents:
            if agent.name == AGENT_NAME:
                print(f"[server] Агент {AGENT_NAME} уже существует: {agent.id}")
                return agent

    except Exception as e:
        print(f"[server] Ошибка получения списка агентов: {e}")

    # Создаем нового агента
    print(f"[server] Создаем нового агента {AGENT_NAME}...")
    agent = await client.create_agent(
        name=AGENT_NAME,
        description="Ассистент интернет-провайдера СМИТ для обработки звонков клиентов"
    )
    print(f"[server] Создан агент: {agent.id}")

    print(f"[server] Регистрация сценариев и инструментов...")

    # Регистрируем все сценарии
    await register_entry(agent)
    await register_new_client(agent)
    await register_support(agent)
    await register_debt(agent)
    await register_blocked_promise(agent)

    # Добавляем глоссарий
    try:
        await agent.create_term(name="Outage", description="Массовый сбой услуги по адресу клиента.")
        await agent.create_term(name="After Hours", description="После 20:00: предложить перезвонить в рабочее время.")
    except:
        pass

    print(f"[server] Агент {AGENT_NAME} готов!")
    return agent

async def start_server_and_load_agent():
    """Запускает сервер и загружает агента"""
    print("[server] Запуск standalone Parlant сервера с SMITAI...")

    # Ждем пока сервер запустится
    print("[server] Ожидание запуска сервера...")
    await asyncio.sleep(5)

    # Подключаемся к серверу
    try:
        client = p.Client(base_url="http://127.0.0.1:8802")

        # Создаем агента
        agent = await create_smitai_agent(client)

        print(f"\n=== SMITAI SERVER READY ===")
        print(f"Сервер: http://localhost:8802")
        print(f"Агент: {agent.name} (ID: {agent.id})")
        print(f"API Endpoint: http://localhost:8802/api/v1/")
        print(f"===========================\n")

        # Держим скрипт активным
        print("[server] Агент загружен. Сервер готов к работе.")
        while True:
            await asyncio.sleep(60)
            print(f"[server] {time.strftime('%H:%M:%S')} - SMITAI server running...")

    except Exception as e:
        print(f"[server] Ошибка подключения к серверу: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    print("[server] Запуск процесса загрузки SMITAI агента...")
    asyncio.run(start_server_and_load_agent())