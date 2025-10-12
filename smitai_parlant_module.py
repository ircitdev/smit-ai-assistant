#!/usr/bin/env python3
"""
Модуль Parlant для агента SMITAI с инструментами
Должен быть загружен при старте сервера
"""

import parlant.sdk as p
from tools_common import (
    fetch_billing_by_phone,
    check_outage_gas,
    create_lead_amocrm,
    promise_payment,
    ping_router
)

async def setup(server: p.Server) -> None:
    """
    Инициализация агента SMITAI с инструментами
    Вызывается при запуске Parlant сервера
    """

    print("[SMITAI] Создаем агента SMITAI с инструментами...")

    # Создаем агента
    agent = await server.create_agent(
        name="SMITAI",
        description="Ассистент интернет-провайдера СМИТ для обработки звонков клиентов"
    )

    print(f"[SMITAI] Создан агент: {agent.id}")

    # 1. Системный промпт для русского языка
    await agent.create_guideline(
        condition="Всегда",
        action=(
            "Ты - ассистент интернет-провайдера СМИТ. "
            "Отвечай ТОЛЬКО на русском языке. "
            "Будь вежливым и профессиональным. "
            "Используй инструменты для получения информации о клиентах."
        ),
    )
    print("[SMITAI] OK Системный промпт добавлен")

    # 2. Приветствие и запрос телефона
    await agent.create_guideline(
        condition="Старт диалога",
        action=(
            "Поприветствуй и попроси номер телефона для проверки договора. "
            "Формат: +79XXXXXXXXX. Пример: +79047758913"
        ),
    )
    print("[SMITAI] OK Приветствие добавлено")

    # 3. Обработка номера телефона с инструментом
    await agent.create_guideline(
        condition="Сообщение клиента содержит номер телефона в формате +7 или 8 или 9",
        action=(
            "Скажи: 'Проверяю ваш номер в системе...' "
            "Извлеки номер телефона из сообщения и проверь договор через fetch_billing_by_phone(phone). "
            "Если формат некорректный — вежливо попроси отправить в формате +79XXXXXXXXX."
        ),
        tools=[fetch_billing_by_phone],
    )
    print("[SMITAI] OK Guideline с fetch_billing_by_phone добавлен")

    # 4. Обработка результатов поиска
    await agent.create_guideline(
        condition="Биллинг: договор найден (found == true)",
        action=(
            "Озвучь сводку из ответа:\\n"
            "- ФИО\\n- Договор №\\n- Адрес\\n"
            "- Тариф\\n"
            "- Баланс (до 2 знаков, ₽; минус — задолженность)\\n\\n"
            "Сохрани в контекст:\\n"
            "  user.phone = phone\\n"
            "  user.fullname = fullname\\n"
            "  user.contract_number = contract_number\\n"
            "  user.address = address\\n"
            "  user.tariff = tariff\\n"
            "  user.balance = balance\\n"
        ),
    )
    print("[SMITAI] OK Guideline для найденных клиентов добавлен")

    # 5. Клиент не найден -> Новый клиент
    await agent.create_guideline(
        condition="Номер не найден в биллинге (found == false)",
        action=(
            "Сообщи: 'По номеру телефона не удалось найти информацию о договоре.' "
            "Сохрани номер телефона в контекст как user.phone. "
            "Произнеси: 'Оформим новый договор. Укажите ваш адрес для подключения.'"
        ),
    )
    print("[SMITAI] OK Guideline для новых клиентов добавлен")

    # 6. Долг
    await agent.create_guideline(
        condition="Договор найден и баланс отрицательный (balance < 0)",
        action=(
            "Сообщи: 'По вашему договору обнаружена задолженность.' "
            "Предложи варианты оплаты и обещанный платеж."
        ),
        tools=[promise_payment],
    )
    print("[SMITAI] OK Guideline для долга добавлен")

    # 7. Проверка сбоев
    await agent.create_guideline(
        condition="Договор найден и баланс неотрицательный (balance >= 0)",
        action=(
            "Проверь наличие сбоя по адресу клиента вызовом check_outage_gas(address). "
            "Используй адрес из контекста user.address."
        ),
        tools=[check_outage_gas],
    )
    print("[SMITAI] OK Guideline для проверки сбоев добавлен")

    # 8. Техподдержка
    await agent.create_guideline(
        condition="Outage не найден (outage.found == false)",
        action=(
            "Сообщи: 'Сбоев по вашему адресу не зафиксировано. Давайте разберёмся подробнее.' "
            "Предложи диагностику оборудования."
        ),
        tools=[ping_router],
    )
    print("[SMITAI] OK Guideline для техподдержки добавлен")

    # 9. amoCRM
    await agent.create_guideline(
        condition="Создание лида в CRM",
        action="Создай лид в amoCRM с информацией о клиенте и его обращении",
        tools=[create_lead_amocrm],
    )
    print("[SMITAI] OK Guideline для amoCRM добавлен")

    # 10. Глоссарий
    try:
        await agent.create_term(name="Outage", description="Массовый сбой услуги по адресу клиента.")
        await agent.create_term(name="After Hours", description="После 20:00: предложить перезвонить в рабочее время.")
        print("[SMITAI] OK Глоссарий добавлен")
    except Exception as e:
        print(f"[SMITAI] Предупреждение при добавлении глоссария: {e}")

    print(f"[SMITAI] ✅ Агент SMITAI готов! ID: {agent.id}")
    print(f"[SMITAI] Все инструменты зарегистрированы и доступны")

    return agent