# scenario_new_client_simple.py
# Упрощенный сценарий нового клиента

import parlant.sdk as p
from tools_simple import (
    check_address_gas,
    get_tariffs_gas,
    get_addons_gas,
    create_lead_amocrm,
    append_lead_gas,
    extract_zone_from_address,
    parse_slot_ru,
)

async def register_new_client(agent: p.Agent):
    # 1) Триггер входа в сценарий
    await agent.create_guideline(
        condition='Произнесена фраза "Номер не найден в биллинге. Новый клиент."',
        action=(
            "Поприветствуй как потенциального нового клиента СМИТ! "
            "Объясни, что для проверки возможности подключения нужен полный адрес: "
            "населённый пункт, улица, номер дома. "
            "Пример: г. Волгоград, ул. Ленина, д. 45"
        ),
    )

    # 2) Клиент прислал адрес → проверяем покрытие
    await agent.create_guideline(
        condition="Новый клиент сообщил адрес",
        action=(
            "Проверяю покрытие по адресу. Выполни check_address_gas(address). "
            "Перед проверкой убери номер дома, если есть."
        ),
        tools=[check_address_gas],
    )

    # 3) Нет покрытия
    await agent.create_guideline(
        condition="Покрытие недоступно (available == false)",
        action=(
            "Сообщи: «По данному адресу подключить пока не можем.» "
            "Спроси, хочет ли клиент оставить заявку, чтобы мы перезвонили, как только появится возможность."
        ),
    )

    # 4) Покрытие есть → тарифы
    await agent.create_guideline(
        condition="Подключение возможно (available == true)",
        action=(
            "Сообщи стоимость подключения: если promo_3000 == true — 3000 ₽, иначе 6000 ₽. "
            "Затем запроси активные тарифы через get_tariffs_gas и предложи варианты."
        ),
        tools=[get_tariffs_gas],
    )

    # 5) Выбран тариф → предложить доп.услуги
    await agent.create_guideline(
        condition="Клиент выбрал тариф",
        action=(
            "Запроси доступные доп.услуги через get_addons_gas. "
            "Предложи дополнительные услуги и спроси, хочет ли что-то подключить."
        ),
        tools=[get_addons_gas],
    )

    # 6) Оформление заявки
    await agent.create_guideline(
        condition="Клиент готов оформить заявку на подключение",
        action=(
            "Собери данные: имя, телефон, ПОЛНЫЙ адрес, выбранный тариф, "
            "выбранные доп.услуги, удобные дата и время подключения. "
            "Затем создай лид в amoCRM и добавь в Google Sheets. "
            "После успешной записи подтверди оформление заявки."
        ),
        tools=[extract_zone_from_address, parse_slot_ru, create_lead_amocrm, append_lead_gas],
    )