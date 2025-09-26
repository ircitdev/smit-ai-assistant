#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import asyncio
import sys
import datetime as dt
sys.path.append('.')

from tools_common import create_address_request
from smart_mock_parlant_server import MockToolContext

async def test_google_sheets_integration():
    print("=== ТЕСТИРОВАНИЕ ИНТЕГРАЦИИ С GOOGLE SHEETS ===\n")

    # Создаем мок-контекст
    context = MockToolContext()

    # Тестовые данные
    timestamp = dt.datetime.now().isoformat() + "Z"
    address = "Москва, ул. Тверская, д. 1, кв. 10"
    full_name = "Иванов Иван Иванович"
    phone = "+79047758913"
    notes = "Заявка из чат-бота на уведомление о расширении покрытия"

    print(f"Отправляем заявку:")
    print(f"- Время: {timestamp}")
    print(f"- Адрес: {address}")
    print(f"- ФИО: {full_name}")
    print(f"- Телефон: {phone}")
    print(f"- Примечания: {notes}")
    print()

    try:
        result = await create_address_request(
            context,
            timestamp,
            address,
            full_name,
            phone,
            notes
        )

        print("Результат:")
        print(f"- Запрос отправлен: {result.data}")

        if 'error' in result.data:
            print(f"❌ ОШИБКА: {result.data['error']}")
        else:
            print("✅ ЗАЯВКА УСПЕШНО ОТПРАВЛЕНА")

    except Exception as e:
        print(f"❌ ИСКЛЮЧЕНИЕ: {e}")

if __name__ == "__main__":
    asyncio.run(test_google_sheets_integration())