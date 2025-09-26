#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import asyncio
import sys
sys.path.append('.')

from tools_common import check_address_gas
from smart_mock_parlant_server import MockToolContext

async def test_moscow_address():
    print("=== ТЕСТИРОВАНИЕ АДРЕСА: Москва, ул. Тверская, д. 1, кв. 10 ===")

    address = "Москва, ул. Тверская, д. 1, кв. 10"
    print(f"Исходный адрес: {address}")

    try:
        # Создаем мок-контекст
        context = MockToolContext()

        # Вызываем проверку адреса
        result = await check_address_gas(context, address)

        print(f"\nРезультат проверки:")
        print(f"- Запрашиваемый адрес: {result.data.get('request_address')}")
        print(f"- Адрес для проверки: {result.data.get('address_for_check')}")
        print(f"- Ответ API: {result.data.get('result')}")

        # Проверяем, найден ли адрес
        api_result = result.data.get('result', {})
        if api_result.get('ok') and api_result.get('found'):
            print("\n✅ АДРЕС НАЙДЕН В ЗОНЕ ПОКРЫТИЯ")
        elif api_result.get('ok') and not api_result.get('found'):
            print("\n❌ АДРЕС НЕ НАЙДЕН В ЗОНЕ ПОКРЫТИЯ")
        else:
            print("\n⚠️ ОШИБКА ПРИ ПРОВЕРКЕ АДРЕСА")

    except Exception as e:
        print(f"\n❌ ОШИБКА: {e}")

if __name__ == "__main__":
    asyncio.run(test_moscow_address())