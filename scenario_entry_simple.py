# scenario_entry_simple.py
# Упрощенный входной сценарий

import parlant.sdk as p
from tools_simple import (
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

    # 3) Договор не найден -> Новый клиент
    await agent.create_guideline(
        condition="Номер не найден в биллинге (found == false)",
        action=(
            "Сообщи: «По номеру не удалось найти информацию о договоре или клиенте.» "
            "Сохрани phone в контекст как user.phone. "
            "Затем произнеси триггер: «Номер не найден в биллинге. Новый клиент.» "
            "для активации сценария нового клиента."
        ),
    )

    # 4) Договор найден — озвучиваем и сохраняем контекст
    await agent.create_guideline(
        condition="Биллинг: договор найден (found == true)",
        action=(
            "Озвучь сводку из ответа:\n"
            "- ФИО\n- Договор №\n- Адрес\n"
            "- Тариф\n"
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

    # 5) Баланс отрицательный -> сценарий Долг
    await agent.create_guideline(
        condition="Биллинг: найден и баланс отрицательный (balance < 0)",
        action=(
            "Сообщи: «По вашему договору обнаружена задолженность. Помогу с оплатой или обещанным платежом.» "
            "Затем произнеси триггер: «Клиент с долгом»."
        ),
    )

    # 6) Баланс неотрицательный -> проверка outage
    await agent.create_guideline(
        condition="Биллинг: найден и баланс неотрицательный (balance >= 0)",
        action=(
            "Проверь наличие сбоя по адресу клиента вызовом check_outage_gas(address) "
            "(address бери из контекста user.address)."
        ),
        tools=[check_outage_gas],
    )

    # 7) Outage не найден -> в техподдержку
    await agent.create_guideline(
        condition="Outage: found == false",
        action=(
            "Сообщи: «Сбоев по вашему адресу не зафиксировано. Давайте разберёмся подробнее.» "
            "Произнеси триггер: «Поддержка» для активации сценария техподдержки."
        ),
    )