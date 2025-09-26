#!/usr/bin/env python3
"""
Создание агента SMITAI через Parlant REST API
Подключается к запущенному Parlant серверу и создает агента с инструментами и сценариями
"""

import asyncio
import os
import time
from dotenv import load_dotenv

# Загружаем переменные окружения
load_dotenv()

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
PARLANT_BASE_URL = os.getenv("PARLANT_BASE_URL", "http://127.0.0.1:8800")

async def create_smitai_agent():
    """Создает агента SMITAI через REST API"""
    print(f"[create_agent] Подключение к Parlant серверу: {PARLANT_BASE_URL}")

    try:
        # Используем Parlant с remote server
        os.environ["PARLANT_BASE_URL"] = PARLANT_BASE_URL
        os.environ["PARLANT_MODE"] = "remote"

        # Создаем Server контекст
        async with p.Server() as server:
            # Получаем список агентов
            try:
                agents = await server.list_agents()
                print(f"[create_agent] Найдено агентов: {len(agents)}")

                # Ищем существующего SMITAI
                for agent in agents:
                    if agent.name == AGENT_NAME:
                        print(f"[create_agent] Агент {AGENT_NAME} уже существует: {agent.id}")
                        return agent

            except Exception as e:
                print(f"[create_agent] Ошибка получения списка агентов: {e}")

            # Создаем нового агента
            print(f"[create_agent] Создаем нового агента {AGENT_NAME}...")
            agent = await server.create_agent(
                name=AGENT_NAME,
                description="Ассистент интернет-провайдера СМИТ для обработки звонков клиентов"
            )
            print(f"[create_agent] Создан агент: {agent.id}")

            print(f"[create_agent] Регистрация сценариев и инструментов...")

            # Регистрируем все сценарии
            await register_entry(agent)
            print(f"[create_agent] OK Сценарий entry зарегистрирован")

            await register_new_client(agent)
            print(f"[create_agent] OK Сценарий new_client зарегистрирован")

            await register_support(agent)
            print(f"[create_agent] OK Сценарий support зарегистрирован")

            await register_debt(agent)
            print(f"[create_agent] OK Сценарий debt зарегистрирован")

            await register_blocked_promise(agent)
            print(f"[create_agent] OK Сценарий blocked_promise зарегистрирован")

            # Добавляем глоссарий
            try:
                await agent.create_term(name="Outage", description="Массовый сбой услуги по адресу клиента.")
                await agent.create_term(name="After Hours", description="После 20:00: предложить перезвонить в рабочее время.")
                print(f"[create_agent] OK Глоссарий добавлен")
            except Exception as e:
                print(f"[create_agent] Предупреждение при добавлении глоссария: {e}")

            print(f"[create_agent] Агент {AGENT_NAME} готов!")
            return agent

    except Exception as e:
        print(f"[create_agent] Ошибка: {e}")
        import traceback
        traceback.print_exc()
        return None

async def main():
    """Основная функция"""
    print(f"\n=== СОЗДАНИЕ АГЕНТА SMITAI ===")
    print(f"Parlant сервер: {PARLANT_BASE_URL}")
    print(f"Имя агента: {AGENT_NAME}")
    print(f"================================\n")

    agent = await create_smitai_agent()

    if agent:
        print(f"\n=== АГЕНТ УСПЕШНО СОЗДАН ===")
        print(f"Имя: {agent.name}")
        print(f"ID: {agent.id}")
        print(f"Интерфейс: {PARLANT_BASE_URL}")
        print(f"API: {PARLANT_BASE_URL}/api/v1/")
        print(f"===========================\n")
    else:
        print(f"\n=== ОШИБКА СОЗДАНИЯ АГЕНТА ===")
        print(f"Проверьте, что Parlant сервер запущен на {PARLANT_BASE_URL}")
        print(f"=============================\n")

if __name__ == "__main__":
    asyncio.run(main())