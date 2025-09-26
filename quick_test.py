#!/usr/bin/env python3
"""
Быстрый тест функции fetch_billing_by_phone для номера +79371944417
"""

import asyncio
import os
import sys
import json
from dotenv import load_dotenv

load_dotenv()
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from tools_common import fetch_billing_by_phone
import parlant.sdk as p

class MockToolContext:
    pass

async def test_phone():
    context = MockToolContext()
    phone = "+79371944417"

    print(f"Тестирую номер: {phone}")

    try:
        result = await fetch_billing_by_phone(context, phone)

        # Получаем данные и выводим как JSON
        if hasattr(result, 'data'):
            data = result.data
            # Преобразуем в JSON строку для безопасного вывода
            json_str = json.dumps(data, ensure_ascii=False, indent=2)
            print("JSON ответ:")
            print(json_str)

            # Также выводим ключевые поля
            if isinstance(data, dict):
                print("\nКлючевые поля:")
                print(f"found: {data.get('found')}")
                print(f"phone: {data.get('phone')}")
                if data.get('found'):
                    print(f"fullname: {data.get('fullname')}")
                    print(f"balance: {data.get('balance')}")
                    print(f"contract_number: {data.get('contract_number')}")
                    print(f"address: {data.get('address')}")
                    print(f"tariff: {data.get('tariff')}")
                else:
                    print(f"readable: {data.get('readable')}")
        else:
            print(f"Результат: {result}")

    except Exception as e:
        print(f"Ошибка: {e}")
        print(f"Тип ошибки: {type(e)}")

if __name__ == "__main__":
    asyncio.run(test_phone())