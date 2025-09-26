#!/usr/bin/env python3
"""
Тест функции fetch_billing_by_phone
"""

import asyncio
import sys
import os
from dotenv import load_dotenv

# Загружаем переменные окружения
load_dotenv()

# Добавляем текущую директорию в путь для импорта
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from tools_common import fetch_billing_by_phone
import parlant.sdk as p

class MockToolContext:
    """Моковый контекст для тестирования"""
    pass

async def test_fetch_billing():
    """Тестируем функцию fetch_billing_by_phone"""

    print("=== ТЕСТ ФУНКЦИИ fetch_billing_by_phone ===\n")

    test_numbers = [
        "+79371944417",  # Ваш номер для тестирования
        "+79889055844",  # Известный тестовый номер
        "+79123456789",  # Случайный номер
        "неправильный_номер"  # Некорректный формат
    ]

    context = MockToolContext()

    for phone in test_numbers:
        print(f"Тестирую номер: {phone}")
        print("-" * 50)

        try:
            result = await fetch_billing_by_phone(context, phone)

            print(f"OK Результат:")
            print(f"   Тип: {type(result)}")

            if hasattr(result, 'data'):
                data = result.data
                print(f"   Данные: {data}")

                if isinstance(data, dict):
                    # Выводим ключевую информацию
                    if 'found' in data:
                        found = data.get('found', False)
                        print(f"   Найден: {found}")

                        if found:
                            print(f"   ФИО: {data.get('fullname', 'N/A')}")
                            print(f"   Договор: {data.get('contract_number', 'N/A')}")
                            print(f"   Адрес: {data.get('address', 'N/A')}")
                            print(f"   Тариф: {data.get('tariff', 'N/A')}")
                            print(f"   Баланс: {data.get('balance', 'N/A')}")
                        else:
                            print(f"   Сообщение: {data.get('readable', 'N/A')}")

                    if 'error' in data:
                        print(f"   ERROR Ошибка: {data['error']}")

            else:
                print(f"   Результат: {result}")

        except Exception as e:
            print(f"ERROR Ошибка при выполнении: {e}")
            print(f"   Тип ошибки: {type(e)}")
            import traceback
            traceback.print_exc()

        print("\n" + "=" * 60 + "\n")

async def test_normalization():
    """Тестируем нормализацию номеров"""

    print("=== ТЕСТ НОРМАЛИЗАЦИИ НОМЕРОВ ===\n")

    from tools_common import normalize_phone, is_valid_phone

    test_cases = [
        "+79371944417",
        "79371944417",
        "89371944417",
        "+7 937 194 44 17",
        "8(937)194-44-17",
        "неправильный_номер"
    ]

    for original in test_cases:
        normalized = normalize_phone(original)
        valid = is_valid_phone(normalized)

        print(f"Исходный: '{original}'")
        print(f"Нормализованный: '{normalized}'")
        print(f"Валидный: {valid}")
        print("-" * 30)

if __name__ == "__main__":
    print("ТЕСТИРОВАНИЕ ФУНКЦИИ fetch_billing_by_phone\n")

    # Сначала тестируем нормализацию
    asyncio.run(test_normalization())

    print("\n")

    # Затем тестируем саму функцию
    asyncio.run(test_fetch_billing())