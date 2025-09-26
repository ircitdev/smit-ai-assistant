#!/usr/bin/env python3
"""
Добавление инструментов к существующему агенту BrcbULBlqy
"""

import asyncio
import os
import sys
from dotenv import load_dotenv

load_dotenv()

# Добавляем путь для импорта tools
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# Импортируем Parlant SDK
import parlant.sdk as p

# Импортируем все инструменты из tools_common
from tools_common import (
    fetch_billing_by_phone,
    check_outage_gas,
    create_lead_amocrm,
    promise_payment,
    ping_router
)

async def add_tools_to_agent():
    """Добавляет инструменты к существующему агенту"""

    agent_id = "BrcbULBlqy"

    # Не используем async with Server() - это создает новый сервер
    # Вместо этого создаем агента напрямую
    agent = p.Agent(id=agent_id)

    print(f"Добавляем инструменты к агенту {agent_id}...")

    try:
        # Добавляем главный guideline с инструментом
        await agent.create_guideline(
            condition="Клиент ввёл номер телефона",
            action=(
                "Проверь договор по номеру. Вызови fetch_billing_by_phone(phone). "
                "Если формат некорректный — вежливо попроси отправить в формате +79XXXXXXXXX."
            ),
            tools=[fetch_billing_by_phone],
        )
        print("✓ Добавлен guideline с fetch_billing_by_phone")

        # Добавляем другие guidelines с инструментами
        await agent.create_guideline(
            condition="Договор найден и баланс неотрицательный (balance >= 0)",
            action=(
                "Проверь наличие сбоя по адресу клиента вызовом check_outage_gas(address). "
                "Используй адрес из контекста user.address."
            ),
            tools=[check_outage_gas],
        )
        print("✓ Добавлен guideline с check_outage_gas")

        await agent.create_guideline(
            condition="Создание лида в amoCRM",
            action="Создай лид в amoCRM с информацией о клиенте",
            tools=[create_lead_amocrm],
        )
        print("✓ Добавлен guideline с create_lead_amocrm")

        # Добавляем системный промпт на русском
        await agent.create_guideline(
            condition="Всегда",
            action=(
                "Ты - ассистент интернет-провайдера СМИТ. "
                "Отвечай ТОЛЬКО на русском языке. "
                "Будь вежливым и профессиональным. "
                "Используй инструменты для получения информации о клиентах."
            ),
        )
        print("✓ Добавлен русский системный промпт")

        print(f"✅ Все инструменты добавлены к агенту {agent_id}!")
        print("Перейдите в браузер и обновите страницу, затем выберите агента SMITAI")

    except Exception as e:
        print(f"❌ Ошибка: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    # Настройка для подключения к существующему серверу
    os.environ["PARLANT_BASE_URL"] = "http://127.0.0.1:8800"
    os.environ["PARLANT_MODE"] = "remote"

    asyncio.run(add_tools_to_agent())