# scenario_entry.py
# Входной сценарий согласно PROJECT_DOCS.md:
# 1. Попросить номер телефона
# 2. fetch_billing_by_phone — поиск в биллинге
# 3. Если НЕ НАЙДЕН → «Новый клиент»
# 4. Если НАЙДЕН и баланс < 0 → «Клиент с долгом»
# 5. Если НАЙДЕН и баланс >= 0 → check_outage_gas по адресу
# 6. Если Outage найден → сообщить и завершить + примечание в лид amoCRM
# 7. Если Outage не найден → триггер «Поддержка»

import parlant.sdk as p
from tools_common import (
    fetch_billing_by_phone,
    check_outage_gas,
    create_lead_amocrm,
)

async def register_entry(agent: p.Agent):
    # 1) Старт: запрос телефона
    await agent.create_guideline(
        condition="Старт диалога",
        action=(
            "Поприветствуй и попроси номер телефона для проверки договора. "
            "Формат: +79XXXXXXXXX. Пример: +79047758913"
        ),
    )

    # 2) Клиент прислал номер -> проверяем биллинг
    await agent.create_guideline(
        condition="Клиент ввёл номер телефона",
        action=(
            "Проверь договор по номеру. Вызови fetch_billing_by_phone(phone). "
            "Если формат некорректный — вежливо попроси отправить в формате +79XXXXXXXXX."
        ),
        tools=[fetch_billing_by_phone],
    )

    # 3) Договор НЕ НАЙДЕН → Новый клиент (согласно PROJECT_DOCS.md)
    await agent.create_guideline(
        condition="Номер не найден в биллинге (found == false)",
        action=(
            "Сообщи: «По номеру телефона не удалось найти информацию о договоре.» "
            "Сохрани номер телефона в контекст как user.phone. "
            "Произнеси триггер: «Номер не найден в биллинге. Новый клиент.» "
            "для активации сценария нового клиента."
        ),
    )

    # 4) Договор найден — озвучиваем и сохраняем контекст
    await agent.create_guideline(
        condition="Биллинг: договор найден (found == true)",
        action=(
            "Озвучь сводку из ответа:\n"
            "- ФИО\n- Договор №\n- Адрес (ставь запятую между нас.пунктом и улицей при необходимости)\n"
            "- Тариф (замени кавычки на «»)\n"
            "- Баланс (до 2 знаков, ₽; минус — задолженность)\n\n"
            "Сохрани в контекст:\n"
            "  user.phone = phone\n"
            "  user.fullname = fullname\n"
            "  user.contract_number = contract_number\n"
            "  user.address = address\n"
            "  user.tariff = tariff\n"
            "  user.balance = balance\n"
        ),
    )

    # 5) Баланс отрицательный → сценарий Долг (согласно PROJECT_DOCS.md)
    await agent.create_guideline(
        condition="Договор найден и баланс отрицательный (balance < 0)",
        action=(
            "Сообщи: «По вашему договору обнаружена задолженность.» "
            "Произнеси триггер: «Клиент с долгом» для активации сценария задолженности."
        ),
    )

    await agent.create_guideline(
        condition="Договор найден и баланс неотрицательный (balance >= 0)",
        action=(
            "Проверь наличие сбоя по адресу клиента вызовом check_outage_gas(address). "
            "Используй адрес из контекста user.address."
        ),
        tools=[check_outage_gas],
    )

    # 7) Outage найден → сообщить и добавить примечание в лид amoCRM (согласно PROJECT_DOCS.md)
    await agent.create_guideline(
        condition="Outage найден (outage.found == true и status == 'down')",
        action=(
            "Обратись по имени-отчеству (2-е и 3-е слово из user.fullname). "
            "Сообщи: «На вашем адресе зафиксирован сбой: {outage.note}. Ведутся работы. "
            "Восстановим до {outage.eta}.» "
            "Создай лид в amoCRM с примечанием о сбое: create_lead_amocrm("
            "pipeline='support', contact={name: user.fullname, phone: user.phone}, "
            "lead={name: 'Сбой сети', notes: 'Outage: ' + outage.note + ', ETA: ' + outage.eta}). "
            "Спроси, нужно ли уведомление о восстановлении."
        ),
        tools=[create_lead_amocrm],
    )

    # 8) Outage не найден → триггер «Поддержка» (согласно PROJECT_DOCS.md)
    await agent.create_guideline(
        condition="Outage не найден (outage.found == false)",
        action=(
            "Сообщи: «Сбоев по вашему адресу не зафиксировано. Давайте разберёмся подробнее.» "
            "Произнеси триггер: «Поддержка» для активации сценария техподдержки."
        ),
    )
