#!/usr/bin/env python3
"""
Настройка существующего агента BrcbULBlqy с инструментами
Подключается к СУЩЕСТВУЮЩЕМУ серверу без создания нового
"""

import asyncio
import os
import sys
import httpx
from dotenv import load_dotenv

load_dotenv()

# Добавляем путь для импорта tools
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import parlant.sdk as p

# Импортируем инструменты
from tools_common import fetch_billing_by_phone, check_outage_gas

async def configure_existing_agent():
    """Настраивает существующего агента через SDK подключение"""

    agent_id = "BrcbULBlqy"
    server_url = "http://127.0.0.1:8800"

    print(f"Настройка агента {agent_id} на сервере {server_url}...")

    # Создаем HTTP клиент для подключения к серверу
    async with httpx.AsyncClient() as http_client:
        # Создаем контейнер с сервисами, указывая URL сервера
        try:
            # Используем HTTP client для создания агента
            # Сначала получим агента
            response = await http_client.get(f"{server_url}/agents/{agent_id}")
            if response.status_code != 200:
                print(f"❌ Агент {agent_id} не найден!")
                return

            agent_data = response.json()
            print(f"✓ Найден агент: {agent_data['name']}")

            # Создаем guidelines через HTTP API
            guidelines = [
                {
                    "condition": "Всегда",
                    "action": "Ты - ассистент интернет-провайдера СМИТ. Отвечай ТОЛЬКО на русском языке. Будь вежливым и профессиональным."
                },
                {
                    "condition": "Старт диалога",
                    "action": "Поприветствуй и попроси номер телефона для проверки договора. Формат: +79XXXXXXXXX. Пример: +79047758913"
                },
                {
                    "condition": "Клиент ввёл номер телефона",
                    "action": "Проверь договор по номеру. Скажи: 'Проверяю ваш номер в системе...' и используй функцию для поиска информации."
                },
                {
                    "condition": "Номер не найден в биллинге",
                    "action": "Сообщи: 'По номеру телефона не удалось найти информацию о договоре. Оформим новый договор.' Переходи к сценарию нового клиента."
                }
            ]

            # Добавляем guidelines
            for i, guideline in enumerate(guidelines, 1):
                try:
                    response = await http_client.post(
                        f"{server_url}/agents/{agent_id}/guidelines",
                        json=guideline,
                        headers={"Content-Type": "application/json"}
                    )
                    if response.status_code in [200, 201]:
                        print(f"✓ Guideline {i} добавлен")
                    else:
                        print(f"❌ Ошибка добавления guideline {i}: {response.status_code} - {response.text}")
                except Exception as e:
                    print(f"❌ Исключение при добавлении guideline {i}: {e}")

            print("✅ Агент настроен!")
            print(f"Перейдите в браузер на {server_url} и обновите страницу")
            print("Выберите агента SMITAI и протестируйте с номером +79371944417")

        except Exception as e:
            print(f"❌ Ошибка настройки агента: {e}")
            import traceback
            traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(configure_existing_agent())