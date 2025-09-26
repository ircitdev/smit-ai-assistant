# scenario_debt.py
# Сценарий: клиент с задолженностью — варианты оплаты, обещанный платёж, автопроверка баланса.
# Дополнено: создание лида в amoCRM (воронка "debt"), фиксация обещанного платежа, развилка в поддержку.

import parlant.sdk as p
from tools_common import (
    create_lead_amocrm,
    promise_payment,
    schedule_callback,
    fetch_billing_by_phone,   # для проверки баланса после оплаты/обещанного платежа
)

async def register_debt(agent: p.Agent):
    # Вход в сценарий (триггеры)
    for trigger in [
        "Клиент с долгом",
        "Обнаружена задолженность по договору",
    ]:
        await agent.create_guideline(
            condition=trigger,
            action=(
                "По вашему договору обнаружена задолженность. "
                "Могу предложить: 1) пополнение счёта; 2) обещанный платёж (временное восстановление до внесения средств). "
                "Как удобнее поступить?\n\n"
                "Если это не вопрос оплаты, а техническая неисправность — скажи «Поддержка», и перейдём в техподдержку."
            ),
        )

    # Автоматическое создание лида в воронке DEBT (согласно PROJECT_DOCS.md)
    await agent.create_guideline(
        condition="Клиент с задолженностью начинает диалог",
        action=(
            "Автоматически создай лид в amoCRM в воронке DEBT со статусом NEW: "
            "create_lead_amocrm(pipeline='debt', "
            "contact={name: user.fullname, phone: user.phone}, "
            "lead={name: 'Задолженность', contract_number: user.contract_number, "
            "balance: user.balance, source: 'inbound_chat', "
            "notes: 'Автофиксация задолженности: ' + user.balance + ' руб.'})."
        ),
        tools=[create_lead_amocrm],
    )

    # Оформление обещанного платежа
    await agent.create_guideline(
        condition="Клиент хочет оформить обещанный платёж",
        action=(
            "Попроси номер договора (если не знаем) и сумму обещанного платежа. "
            "Если клиент не уверен — предложи ориентироваться на сумму задолженности или комфортную сумму. "
            "После подтверждения вызови promise_payment(contract_number, amount). "
            "Если ToolResult.ok == true — скажи, что обещанный платёж оформлен и сервис скоро восстановится. "
            "Предупреди о сроке внесения реального платежа (в ближайшие дни). "
            "Автоматически обнови лид в amoCRM со статусом PAY (ожидает оплаты)."
        ),
        tools=[promise_payment],
    )

    # Автоматическая фиксация обещанного платежа в amoCRM (согласно PROJECT_DOCS.md)
    await agent.create_guideline(
        condition="Обещанный платёж успешно оформлен",
        action=(
            "Автоматически обнови лид в amoCRM в воронке DEBT со статусом PAY: "
            "create_lead_amocrm(pipeline='debt', contact={name: user.fullname, phone: user.phone}, "
            "lead={name: 'Обещанный платёж', contract_number: user.contract_number, "
            "notes: 'Оформлен ОП по договору ' + user.contract_number + ', сумма ' + amount + ' руб.'})."
        ),
        tools=[create_lead_amocrm],
    )

    # Автопроверка баланса ПОСЛЕ обещанного платежа или оплаты
    await agent.create_guideline(
        condition="Нужно проверить баланс после платежа/обещанного платежа",
        action=(
            "Попроси номер телефона и вызови fetch_billing_by_phone(phone). "
            "Если found == true — озвучь обновлённый баланс. "
            "Если баланс стал >= 0 — поздравь с восстановлением и автоматически обнови лид в amoCRM "
            "на статус DONE (погашено) в воронке DEBT. "
            "Если всё ещё минус — предложи пополнить или оставить напоминание."
        ),
        tools=[fetch_billing_by_phone],
    )

    # Клиент хочет оплатить сам
    await agent.create_guideline(
        condition="Клиент хочет пополнить самостоятельно",
        action=(
            "Подскажи варианты: мобильное приложение банка по реквизитам, личный кабинет провайдера, терминалы. "
            "Спроси, выслать ли SMS/ссылку на ЛК и нужно ли напоминание позже."
        ),
    )

    # Клиент пока не готов — перезвон
    await agent.create_guideline(
        condition="Клиент пока не готов оплачивать",
        action=(
            "Предложи напоминание/перезвон в удобное время. "
            "Если согласен — спроси имя, номер и когда удобно. "
            "Запланируй через schedule_callback(name, phone, when) и подтверди."
        ),
        tools=[schedule_callback],
    )

    # Развилка в поддержку (если проблема техническая)
    await agent.create_guideline(
        condition="Клиент сообщает о технической проблеме при наличии задолженности",
        action=(
            "Сообщи, что перенаправишь в техподдержку для диагностики. "
            "Произнеси триггер «Поддержка» для перехода в сценарий техподдержки."
        ),
    )
