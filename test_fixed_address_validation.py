#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import asyncio
import json
import sys
sys.path.append('.')

from tools_common import check_address_gas, extract_city_from_address, is_city_allowed
from smart_mock_parlant_server import MockToolContext

async def test_fixed_address_validation():
    print("=== ТЕСТИРОВАНИЕ ИСПРАВЛЕННОЙ ВАЛИДАЦИИ АДРЕСОВ ===\n")

    test_cases = [
        # Случай 1: Москва (должен быть отклонен)
        "Москва, ул. Тверская, д. 1, кв. 10",

        # Случай 2: Волгоград (должен пройти)
        "Волгоград, ул. Советская, д. 5",

        # Случай 3: Волжский (должен пройти)
        "г. Волжский, пр. Ленина, 15",

        # Случай 4: Светлоярский район (должен пройти)
        "Светлоярский район, Червлёное, ул. Абрикосовая 1",

        # Случай 5: Санкт-Петербург (должен быть отклонен)
        "СПб, Невский проспект, 1",

        # Случай 6: Адрес без города (должен пройти, если улица найдена)
        "ул. Тверская"
    ]

    context = MockToolContext()

    for i, address in enumerate(test_cases, 1):
        print(f"\n{'='*60}")
        print(f"ТЕСТ {i}: {address}")
        print('='*60)

        # Тестируем извлечение города
        city = extract_city_from_address(address)
        city_allowed = is_city_allowed(city) if city else "Не определен"

        print(f"Извлеченный город: '{city}'")
        print(f"Город разрешен: {city_allowed}")

        try:
            # Тестируем полную проверку адреса
            result = await check_address_gas(context, address)
            data = result.data

            print(f"\nРезультат проверки:")
            print(f"- Город определен: {data.get('city_detected', 'Не определен')}")
            print(f"- Город разрешен: {data.get('city_allowed', 'Не определен')}")
            print(f"- Адрес найден: {data.get('result', {}).get('found', False)}")

            if data.get('result', {}).get('error'):
                print(f"- Ошибка: {data['result']['error']}")
            elif data.get('result', {}).get('found'):
                print(f"- Полный адрес: {data['result'].get('address_full', '')}")
            else:
                print("- Адрес не найден в зоне покрытия")

        except Exception as e:
            print(f"Ошибка: {e}")

    print(f"\n{'='*60}")
    print("ТЕСТИРОВАНИЕ ЗАВЕРШЕНО")
    print('='*60)

if __name__ == "__main__":
    asyncio.run(test_fixed_address_validation())