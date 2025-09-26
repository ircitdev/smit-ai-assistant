#!/usr/bin/env python3
"""
Создание агента SMITAI через прямой REST API к рабочему серверу
"""

import requests
import json

def create_agent_with_rest():
    """Создает агента через REST API"""

    base_url = "http://127.0.0.1:8800"

    # 1. Создаем агента
    agent_data = {
        "name": "SMITAI",
        "description": "Ассистент интернет-провайдера СМИТ для обработки звонков клиентов"
    }

    print("Создаем агента...")
    response = requests.post(f"{base_url}/agents", json=agent_data)
    print(f"Статус: {response.status_code}")
    print(f"Ответ: {response.text}")

    if response.status_code != 200:
        print("Ошибка создания агента!")
        return None

    agent = response.json()
    agent_id = agent["id"]
    print(f"Создан агент: {agent_id}")

    # 2. Добавляем русский системный промпт
    guideline_data = {
        "condition": "Всегда",
        "action": "Ты - ассистент интернет-провайдера СМИТ. Отвечай ТОЛЬКО на русском языке. Будь вежливым и профессиональным. Используй инструменты для получения информации о клиентах."
    }

    print("Добавляем системный промпт...")
    response = requests.post(f"{base_url}/agents/{agent_id}/guidelines", json=guideline_data)
    print(f"Guideline статус: {response.status_code}")

    # 3. Добавляем приветствие
    guideline_data = {
        "condition": "Старт диалога",
        "action": "Поприветствуй и попроси номер телефона для проверки договора. Формат: +79XXXXXXXXX. Пример: +79047758913"
    }

    print("Добавляем приветствие...")
    response = requests.post(f"{base_url}/agents/{agent_id}/guidelines", json=guideline_data)
    print(f"Приветствие статус: {response.status_code}")

    print(f"Агент создан: {agent_id}")
    print(f"Теперь перейдите в браузер на http://127.0.0.1:8800 и обновите страницу")

    return agent_id

if __name__ == "__main__":
    create_agent_with_rest()