#!/usr/bin/env python3
"""
Простой тест работы агента и сценариев
"""

import asyncio
import os
from dotenv import load_dotenv

load_dotenv()

import parlant.sdk as p

PARLANT_BASE_URL = os.getenv("PARLANT_BASE_URL", "http://127.0.0.1:8800")

async def test_agent_interaction():
    """Тестирует взаимодействие с агентом SMITAI"""

    os.environ["PARLANT_BASE_URL"] = PARLANT_BASE_URL
    os.environ["PARLANT_MODE"] = "remote"

    print(f"Подключение к Parlant: {PARLANT_BASE_URL}")

    # Подключаемся к удаленному серверу без запуска собственного
    server = p.Server()

    try:
        # Найдем агента SMITAI
        agents = await server.list_agents()
        smitai_agent = None

        for agent in agents:
            if agent.name == "SMITAI":
                smitai_agent = agent
                break

        if not smitai_agent:
            print("ERROR: Агент SMITAI не найден!")
            return

        print(f"Найден агент SMITAI: {smitai_agent.id}")

        # Создаем новую сессию
        session = await smitai_agent.create_session()
        print(f"Создана сессия: {session.id}")

        # Тест 1: Начинаем диалог
        print("\n=== ТЕСТ 1: Приветствие ===")
        response1 = await session.send_user_message("Привет!")
        print(f"Ответ агента: {response1.message.content}")

        # Тест 2: Отправляем номер телефона
        print("\n=== ТЕСТ 2: Номер телефона ===")
        response2 = await session.send_user_message("+79371944417")
        print(f"Ответ агента: {response2.message.content}")

        # Проверяем, были ли вызваны инструменты
        if response2.tool_results:
            print("✅ Инструменты были вызваны:")
            for tool_result in response2.tool_results:
                print(f"  - {tool_result.tool_name}: {tool_result.data}")
        else:
            print("❌ Инструменты НЕ были вызваны")

        print(f"\n=== РЕЗУЛЬТАТ ===")
        print(f"Агент ID: {smitai_agent.id}")
        print(f"Сессия ID: {session.id}")
        print(f"Последний ответ: {response2.message.content}")

    finally:
        await server.close()

if __name__ == "__main__":
    asyncio.run(test_agent_interaction())