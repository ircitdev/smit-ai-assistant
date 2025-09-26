#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import asyncio
import httpx
import json
import os
from dotenv import load_dotenv

# Загружаем переменные окружения
load_dotenv()

async def debug_moscow_api():
    print("=== ОТЛАДКА GOOGLE APPS SCRIPT API ДЛЯ МОСКВЫ ===\n")

    # Получаем URL из переменных окружения
    gas_url = os.getenv('GOOGLE_SHEETS_LINK')
    print(f"Google Apps Script URL: {gas_url}")

    # Тестируем разные варианты адресов
    test_addresses = [
        "Москва, ул. Тверская",
        "Москва",
        "ул. Тверская",
        "Тверская",
        "Moscow"
    ]

    for address in test_addresses:
        print(f"\n--- ТЕСТИРУЕМ: '{address}' ---")
        try:
            async with httpx.AsyncClient(timeout=15.0, follow_redirects=True) as client:
                response = await client.post(
                    gas_url,
                    params={"path": "check_address"},
                    json={"address": address}
                )
                print(f"HTTP Status: {response.status_code}")

                if response.status_code == 200:
                    data = response.json()
                    print(f"Ответ API:")
                    print(json.dumps(data, indent=2, ensure_ascii=False))
                else:
                    print(f"Ошибка HTTP: {response.text}")

        except Exception as e:
            print(f"Ошибка: {e}")

if __name__ == "__main__":
    asyncio.run(debug_moscow_api())