#!/usr/bin/env python3
"""
Пересоздание агента SMITAI - удаляем старого и создаем нового
"""

import asyncio
import os
from dotenv import load_dotenv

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

async def recreate_smitai_agent():
    """Пересоздает агента SMITAI"""
    print(f"[recreate] Подключение к Parlant серверу: {PARLANT_BASE_URL}")

    try:
        os.environ["PARLANT_BASE_URL"] = PARLANT_BASE_URL
        os.environ["PARLANT_MODE"] = "remote"

        async with p.Server() as server:
            print(f"[recreate] Получение списка агентов...")

            # Удаляем всех агентов SMITAI
            try:
                agents = await server.list_agents()
                for agent in agents:
                    if agent.name == AGENT_NAME:
                        print(f"[recreate] Удаляем старого агента SMITAI: {agent.id}")
                        await server.delete_agent(agent.id)
            except Exception as e:
                print(f"[recreate] Ошибка удаления старых агентов: {e}")

            # Создаем нового агента
            print(f"[recreate] Создаем НОВОГО агента {AGENT_NAME}...")
            agent = await server.create_agent(
                name=AGENT_NAME,
                description="Ассистент интернет-провайдера СМИТ для обработки звонков клиентов"
            )
            print(f"[recreate] Создан агент: {agent.id}")

            # Добавляем системный промпт для русского языка
            await agent.create_guideline(
                condition="Всегда",
                action=(
                    "Ты - ассистент интернет-провайдера СМИТ. "
                    "Отвечай ТОЛЬКО на русском языке. "
                    "Будь вежливым и профессиональным. "
                    "Используй инструменты для получения информации о клиентах."
                ),
            )

            print(f"[recreate] Регистрация сценариев и инструментов...")

            # Регистрируем все сценарии
            await register_entry(agent)
            print(f"[recreate] OK Сценарий entry зарегистрирован")

            await register_new_client(agent)
            print(f"[recreate] OK Сценарий new_client зарегистрирован")

            await register_support(agent)
            print(f"[recreate] OK Сценарий support зарегистрирован")

            await register_debt(agent)
            print(f"[recreate] OK Сценарий debt зарегистрирован")

            await register_blocked_promise(agent)
            print(f"[recreate] OK Сценарий blocked_promise зарегистрирован")

            # Добавляем глоссарий
            try:
                await agent.create_term(name="Outage", description="Массовый сбой услуги по адресу клиента.")
                await agent.create_term(name="After Hours", description="После 20:00: предложить перезвонить в рабочее время.")
                print(f"[recreate] OK Глоссарий добавлен")
            except Exception as e:
                print(f"[recreate] Предупреждение при добавлении глоссария: {e}")

            print(f"[recreate] OK Агент {AGENT_NAME} готов!")
            return agent

    except Exception as e:
        print(f"[recreate] Ошибка: {e}")
        import traceback
        traceback.print_exc()
        return None

async def main():
    print(f"\n=== ПЕРЕСОЗДАНИЕ АГЕНТА SMITAI ===")
    print(f"Parlant сервер: {PARLANT_BASE_URL}")
    print(f"Имя агента: {AGENT_NAME}")
    print(f"==================================\n")

    agent = await recreate_smitai_agent()

    if agent:
        print(f"\n=== АГЕНТ УСПЕШНО ПЕРЕСОЗДАН ===")
        print(f"Имя: {agent.name}")
        print(f"ID: {agent.id}")
        print(f"Интерфейс: {PARLANT_BASE_URL}")
        print(f"===============================\n")
        print("Перейдите в браузер и обновите страницу!")
        print("Выберите нового агента SMITAI и попробуйте отправить +79371944417")
    else:
        print(f"\n=== ОШИБКА ПЕРЕСОЗДАНИЯ АГЕНТА ===")
        print(f"Проверьте, что Parlant сервер запущен на {PARLANT_BASE_URL}")
        print(f"==================================\n")

if __name__ == "__main__":
    asyncio.run(main())