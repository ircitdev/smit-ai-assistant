#!/usr/bin/env python3
"""
Простой тест @p.tool функций
"""

import asyncio
import os
from dotenv import load_dotenv

# Загружаем переменные окружения
load_dotenv()

import parlant.sdk as p
from tools_common import fetch_billing_by_phone

async def simple_test():
    """Простейший тест tool функции"""
    print("[test] Тестируем fetch_billing_by_phone напрямую...")

    try:
        # Создаем простой ToolContext
        context = p.ToolContext(
            session_id="test_session",
            agent_id="test_agent",
            customer_id="test_customer"
        )

        # Тестируем с номером +79123456789
        print("[test] Вызываем fetch_billing_by_phone('+79123456789')...")
        result = await fetch_billing_by_phone(context, "+79123456789")

        print(f"[result] Тип результата: {type(result)}")
        print(f"[result] Результат: {result}")

        if hasattr(result, 'data'):
            print(f"[result] Данные: {result.data}")

        if hasattr(result, 'ok'):
            print(f"[result] Статус ok: {result.ok}")

        # Проверяем содержимое ответа
        result_str = str(result)
        if "found" in result_str:
            print("✅ Инструмент выполнился с реальными данными!")
        else:
            print("❌ Результат не содержит 'found'")

    except Exception as e:
        print(f"[error] Ошибка: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(simple_test())