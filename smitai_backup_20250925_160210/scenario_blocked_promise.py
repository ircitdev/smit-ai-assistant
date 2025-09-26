# scenario_blocked_promise.py
# Сценарий: соединение заблокировано из-за долга -> оформить обещанный платёж и подсказать дальнейшие шаги.

import parlant.sdk as p
from tools_common import (
    promise_payment,
    fetch_billing_by_phone,
    schedule_callback,
    create_lead_amocrm,
)

async def register_blocked_promise(agent: p.Agent):
    # Триггеры входа
    for trigger in [
        "Блокировка из-за задолженности",
        "Интернет заблокирован из-за долга",
        "Нет доступа: блокировка по договору",
    ]:
        await agent.create_guideline(
            condition=trigger,
            action=(
                "Похоже, доступ ограничен из-за задолженности. "
                "Могу оформить обещанный платёж, чтобы временно восстановить услугу до внесения средств. "
                "Готовы оформить сейчас?"
            ),
        )

    # Оформление обещанного платежа (ускорённый флоу)
    await agent.create_guideline(
        condition="Готовы оформить обещанный платёж (при блокировке)",
        action=(
            "Попроси номер договора и минимальную сумму (или предложи сумму задолженности). "
            "Вызови promise_payment(contract_number, amount). "
            "Если ToolResult.ok == true — сообщи, что заявка принята и доступ восстановится после обработки. "
            "Автоматически создай лид в amoCRM в воронке DEBT: create_lead_amocrm(pipeline='debt', "
            "contact={name, phone}, lead={name: 'Блокировка снята', notes: 'Обещанный платёж при блокировке'}). "
            "Предложи проверить баланс сейчас."
        ),
        tools=[promise_payment, create_lead_amocrm],
    )

    # Проверка баланса после оформления
    await agent.create_guideline(
        condition="Проверить баланс после обещанного платежа (при блокировке)",
        action=(
            "Попроси номер телефона и вызови fetch_billing_by_phone(phone). "
            "Озвучь обновлённый баланс. "
            "Если баланс >= 0 — поздравь с восстановлением. Если ещё минус — объясни, что обещанный платёж уже учтён, "
            "и можно либо подождать обновления статуса, либо внести недостающую сумму."
        ),
        tools=[fetch_billing_by_phone],
    )

    # Перезвон инженера/оператора, если нужно сопровождение
    await agent.create_guideline(
        condition="Нужно сопровождение после блокировки",
        action=(
            "Предложи перезвон в удобное время для проверки статуса/помощи. "
            "Собери имя, телефон, окно времени и создай напоминание через schedule_callback(name, phone, when)."
        ),
        tools=[schedule_callback],
    )
