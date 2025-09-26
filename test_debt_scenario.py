#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import asyncio
import sys
sys.path.append('.')

from smart_mock_parlant_server import handle_conversation

async def test_debt_scenario():
    """Тестирует сценарий работы с задолженностью"""

    print("=== ТЕСТИРОВАНИЕ СЦЕНАРИЯ ЗАДОЛЖЕННОСТИ ===\n")

    # Имитируем контекст клиента с задолженностью
    test_context = {
        "stage": "debt_scenario",
        "debt_stage": "initial",
        "user": {
            "phone": "+79370850386",
            "fullname": "Овчинникова Татьяна Николаевна"
        },
        "client": {
            "contract_number": "0838",
            "fullname": "Овчинникова Татьяна Николаевна",
            "address": "село, Ивановка Шоссейная 3",
            "tariff": "2024_Для Тебя",
            "balance": -610.88
        }
    }

    session_id = "test-debt-session"

    # Тестируем различные этапы
    test_cases = [
        # Этап 1: Начальное предложение вариантов
        ("любое сообщение", "initial"),

        # Этап 2: Выбор вариантов
        ("1", "options"),
        ("пополнить", "options"),
        ("2", "options"),
        ("обещанный платёж", "options"),
        ("3", "options"),

        # Этап 3: Обещанный платёж - согласование
        ("да", "promise_info"),

        # Этап 4: Указание даты
        ("до 30 сентября", "promise_date"),

        # Этап 5: Подтверждение
        ("да", "promise_confirm"),
    ]

    for message, expected_stage in test_cases:
        print(f"{'='*60}")
        print(f"ТЕСТ: Сообщение '{message}' на этапе '{expected_stage}'")
        print(f"{'='*60}")

        # Устанавливаем нужный этап
        if expected_stage != "initial":
            test_context["debt_stage"] = expected_stage

        try:
            response = await handle_conversation(session_id, message, test_context)
            print(f"Ответ бота:")
            print(response)
            print(f"\nТекущий этап: {test_context.get('debt_stage', 'unknown')}")

        except Exception as e:
            print(f"ОШИБКА: {e}")

        print()

        # Небольшая пауза для читаемости
        await asyncio.sleep(0.5)

    print("=== ТЕСТИРОВАНИЕ ЗАВЕРШЕНО ===")

if __name__ == "__main__":
    asyncio.run(test_debt_scenario())