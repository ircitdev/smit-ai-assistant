#!/usr/bin/env python3
"""
Простой тест для проверки работы SMIT-ассистента
"""

import asyncio
import sys
from tools_common import (
    fetch_billing_by_phone,
    get_working_hours,
    check_address_gas,
    get_tariffs_gas
)
from parlant.core.tools import ToolContext

async def test_tools():
    """Тестирование инструментов ассистента"""
    print("=== Тест инструментов SMIT-ассистента ===\n")
    
    # Создаем фиктивный контекст
    context = ToolContext(agent_id="test", session_id="test_session", customer_id="test_customer")
    
    # 1. Тест времени работы
    print("1. Тестируем рабочие часы...")
    try:
        result = await get_working_hours(context)
        print(f"OK Рабочие часы: {result.data}")
    except Exception as e:
        print(f"ОШИБКА: {e}")
    
    print()
    
    # 2. Тест поиска в биллинге (с фиктивным номером)
    print("2. Тестируем поиск в биллинге...")
    test_phone = "+79047758913"  # Тестовый номер
    try:
        result = await fetch_billing_by_phone(context, test_phone)
        if hasattr(result, 'is_error') and result.is_error:
            print(f"ПРЕДУПРЕЖДЕНИЕ Ошибка биллинга: {result.data.get('error', 'Unknown error')}")
        else:
            print(f"OK Результат поиска: {result.data.get('readable', 'No data')}")
    except Exception as e:
        print(f"ОШИБКА: {e}")
    
    print()
    
    # 3. Тест получения тарифов
    print("3. Тестируем получение тарифов...")
    try:
        result = await get_tariffs_gas(context, active=True)
        if hasattr(result, 'is_error') and result.is_error:
            print(f"ПРЕДУПРЕЖДЕНИЕ Ошибка тарифов: {result.data.get('error', 'Unknown error')}")
        else:
            tariffs = result.data.get('tariffs', [])
            print(f"OK Найдено тарифов: {len(tariffs)}")
            for tariff in tariffs[:3]:  # Показываем первые 3
                print(f"  - {tariff.get('name', 'N/A')}: {tariff.get('price_rub', 'N/A')} руб/мес")
    except Exception as e:
        print(f"ОШИБКА: {e}")
    
    print()
    
    # 4. Тест проверки адреса
    print("4. Тестируем проверку адреса...")
    test_address = "ул. Советская, 5"
    try:
        result = await check_address_gas(context, test_address)
        if hasattr(result, 'is_error') and result.is_error:
            print(f"ПРЕДУПРЕЖДЕНИЕ Ошибка проверки адреса: {result.data.get('error', 'Unknown error')}")
        else:
            print(f"OK Результат проверки адреса: {result.data}")
    except Exception as e:
        print(f"ОШИБКА: {e}")
    
    print("\n=== Тест завершен ===")

def main():
    """Запуск тестов"""
    try:
        asyncio.run(test_tools())
    except KeyboardInterrupt:
        print("\nТест прерван пользователем")
    except Exception as e:
        print(f"Критическая ошибка: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()