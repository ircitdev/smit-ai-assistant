#!/usr/bin/env python3
"""
Правильная настройка SMITAI агента согласно документации Parlant
"""

import asyncio
import os
from dotenv import load_dotenv

# Загружаем переменные окружения
load_dotenv()

import parlant.sdk as p

# Импортируем все инструменты
from tools_common import (
    fetch_billing_by_phone,
    check_outage_gas,
    create_lead_amocrm,
    promise_payment,
    ping_router
)

async def create_smitai_agent():
    """Создает SMITAI агента согласно официальной документации"""

    print("Создание SMITAI агента...")

    # Правильный способ создания агента согласно документации
    async with p.Server() as server:
        # Создаем агента
        agent = await server.create_agent(
            name="SMITAI",
            description="Ассистент интернет-провайдера СМИТ для обработки звонков клиентов"
        )

        print(f"Агент создан: {agent.id}")

        # 1. Системная настройка языка
        await agent.create_guideline(
            condition="Всегда",
            action=(
                "Ты - ассистент интернет-провайдера СМИТ. "
                "Отвечай ТОЛЬКО на русском языке. "
                "Будь вежливым и профессиональным."
            ),
        )

        # 2. Приветствие
        await agent.create_guideline(
            condition="Начало разговора или приветствие",
            action=(
                "Поприветствуй клиента и попроси номер телефона для проверки договора. "
                "Скажи: 'Здравствуйте! Для работы с вашим договором укажите номер телефона в формате +79XXXXXXXXX'"
            ),
        )

        # 3. Обработка номера телефона (главный сценарий)
        await agent.create_guideline(
            condition="Пользователь ввел номер телефона",
            action=(
                "Скажи: 'Проверяю ваш номер в системе...' "
                "Используй функцию fetch_billing_by_phone для поиска информации о договоре. "
                "Если формат номера неправильный, вежливо попроси правильный формат."
            ),
            tools=[fetch_billing_by_phone],
        )

        # 4. Договор найден
        await agent.create_guideline(
            condition="fetch_billing_by_phone вернул found: true",
            action=(
                "Представь информацию о договоре: ФИО, номер договора, адрес, тариф, баланс. "
                "Если баланс отрицательный - предложи способы пополнения. "
                "Если баланс положительный - проверь сбои по адресу."
            ),
            tools=[check_outage_gas, promise_payment],
        )

        # 5. Договор НЕ найден -> Новый клиент
        await agent.create_guideline(
            condition="fetch_billing_by_phone вернул found: false",
            action=(
                "Скажи: 'По вашему номеру договор не найден. Оформим новое подключение!' "
                "Попроси указать адрес для проверки возможности подключения."
            ),
        )

        # 6. Сбои не найдены -> Техподдержка
        await agent.create_guideline(
            condition="check_outage_gas не нашел сбоев",
            action=(
                "Скажи: 'Сбоев по вашему адресу не зафиксировано. Опишите проблему подробнее.' "
                "Предложи диагностику оборудования."
            ),
            tools=[ping_router, create_lead_amocrm],
        )

        # 7. Добавляем термины
        await agent.create_term(
            name="Outage",
            description="Массовый сбой интернета по адресу клиента"
        )

        await agent.create_term(
            name="Новый клиент",
            description="Клиент без договора, нужно оформление подключения"
        )

        print("Все guidelines и термины добавлены")
        print(f"Sandbox UI: http://localhost:8800")
        print(f"Агент ID: {agent.id}")

        # Ждем, пока пользователь не остановит
        print("Нажмите Ctrl+C для остановки...")
        try:
            while True:
                await asyncio.sleep(1)
        except KeyboardInterrupt:
            print("Остановка агента...")

async def main():
    """Главная функция"""

    # Проверяем API ключ
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key or api_key == "your_openai_api_key_here":
        print("OPENAI_API_KEY не установлен в .env файле!")
        return

    print(f"API ключ найден: {api_key[:20]}...")

    await create_smitai_agent()

if __name__ == "__main__":
    asyncio.run(main())