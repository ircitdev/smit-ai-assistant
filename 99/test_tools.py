#!/usr/bin/env python3
"""
Тест выполнения инструментов @p.tool
"""
import asyncio
import os
from dotenv import load_dotenv

# Загружаем переменные окружения
load_dotenv()

# Убеждаемся что API ключ установлен из переменных окружения
api_key = os.getenv("OPENAI_API_KEY")
if not api_key:
    raise ValueError("OPENAI_API_KEY must be set in environment variables")
os.environ["OPENAI_API_KEY"] = api_key

# Импортируем инструмент напрямую
from tools_common import fetch_billing_by_phone

async def test_tools():
    """Тестируем прямой вызов tools"""
    print("[test] Тестируем прямой вызов fetch_billing_by_phone...")

    try:
        # Создаем простой ToolContext
        import parlant.sdk as p
        context = p.ToolContext(session_id="test_session", agent_id="test_agent", customer_id="test_customer")

        # Тестируем с номером +79123456789
        result = await fetch_billing_by_phone(context, "+79123456789")
        print(f"[result] {result}")

        if hasattr(result, 'data') and result.data and "found" in result.data:
            print("[status] ✅ Инструмент выполнился реально")
            print(f"[data] {result.data}")
        else:
            print("[status] ❌ Получен неожиданный результат")
            print(f"[result_type] {type(result)}")

    except Exception as e:
        print(f"[error] Ошибка при выполнении: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(test_tools())