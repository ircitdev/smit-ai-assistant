#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import asyncio
import json
import sys
sys.path.append('.')

from tools_common import check_address_gas, get_tariffs_gas
from smart_mock_parlant_server import MockToolContext

async def test_full_json_response():
    print("=== ПОЛНЫЙ JSON ОТВЕТ ДЛЯ АДРЕСА: Москва, ул. Тверская, д. 1, кв. 10 ===\n")

    address = "Москва, ул. Тверская, д. 1, кв. 10"
    print(f"Исходный адрес: {address}")

    try:
        context = MockToolContext()

        # 1. Проверяем адрес
        print("\n1. ПРОВЕРКА АДРЕСА:")
        address_result = await check_address_gas(context, address)
        print(json.dumps(address_result.data, indent=2, ensure_ascii=False))

        # 2. Получаем тарифы (если адрес найден)
        api_result = address_result.data.get('result', {})
        if api_result.get('ok') and api_result.get('found'):
            print("\n2. СПИСОК ТАРИФОВ:")
            tariffs_result = await get_tariffs_gas(context, active=True)
            print(json.dumps(tariffs_result.data, indent=2, ensure_ascii=False))
        else:
            print("\n❌ АДРЕС НЕ НАЙДЕН - ТАРИФЫ НЕ ЗАГРУЖАЮТСЯ")

    except Exception as e:
        print(f"\n❌ ОШИБКА: {e}")

if __name__ == "__main__":
    asyncio.run(test_full_json_response())