# scenario_new_client.py
# Сценарий: Новый клиент (номер не найден в биллинге)
# Цепочка: номер не найден -> адрес -> покрытие -> тарифы -> доп.услуги -> заявка (amoCRM + GAS)

import parlant.sdk as p
from tools_common import (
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

    # 1) Клиент прислал адрес → проверяем покрытие (без номера дома)
    await agent.create_guideline(
        condition="Новый клиент сообщил адрес",
        action=(
            "Проверяю покрытие по адресу. Выполни check_address_gas(address). "
            "Перед проверкой убери номер дома, если есть."
        ),
        tools=[check_address_gas],
    )

    # 2) Нет покрытия → B2C воронка со статусом NO_COVER (согласно PROJECT_DOCS.md)
    await agent.create_guideline(
        condition="Покрытие недоступно (available == false)",
        action=(
            "Сообщи: «По данному адресу подключение пока недоступно.» "
            "Спроси, хочет ли оставить заявку для уведомления о появлении покрытия. "
            "Если согласен — попроси имя и телефон, создай лид в amoCRM: "
            "create_lead_amocrm(pipeline='b2c', "
            "contact={name, phone}, "
            "lead={name: 'Ожидание покрытия', address_full, "
            "notes: 'Нет покрытия в зоне, ожидает уведомления'}). "
            "Лид будет в статусе NO_COVER согласно B2C воронке."
        ),
        tools=[create_lead_amocrm],
    )

    # 3) Покрытие есть → тарифы (статус COVERED в B2C воронке согласно PROJECT_DOCS.md)
    await agent.create_guideline(
        condition="Подключение возможно (available == true)",
        action=(
            "Сообщи стоимость подключения: если promo_3000 == true — 3000 ₽, иначе 6000 ₽. "
            "Создай лид в amoCRM со статусом COVERED: create_lead_amocrm(pipeline='b2c', "
            "contact={name: user.phone, phone: user.phone}, "
            "lead={name: 'Новое подключение', address_full, notes: 'Зона покрытия подтверждена'}). "
            "Затем запроси активные тарифы через get_tariffs_gas и предложи варианты."
        ),
        tools=[create_lead_amocrm, get_tariffs_gas],
    )

    # 4) Уточнение потребностей и выбор тарифа (без отдельного tool — беседа)
    await agent.create_guideline(
        condition="Клиент рассматривает тарифы",
        action=(
            "Уточни потребности клиента: нужна ли ТВ-подписка и примерно сколько каналов; "
            "требуемая скорость (30/70/100 Мбит/с); важен ли роутер включённый в тариф; бюджет (руб/мес); "
            "для чего интернет (экономия / работа-игры / семья). На основе ответа кратко порекомендуй тариф и 1–2 альтернативы. "
            "Заверши вопросом: «Какой тариф выбираем?»"
        ),
    )

    # 5) Выбран тариф → предложить доп.услуги
    await agent.create_guideline(
        condition="Клиент выбрал тариф",
        action=(
            "Запроси доступные доп.услуги через get_addons_gas. "
            "Если в выбранном тарифе router_included == false — предложи роутер: покупка (несколько моделей) или аренда. "
            "Также предложи: постоянный IP-адрес; видеонаблюдение (1/2/8+ камер). "
            "Спроси, хочет ли клиент подключить что-то дополнительно. "
            "Собери выбор клиента в виде списка addon'ов (строка через запятую: 'router,ip,cctv2')."
        ),
        tools=[get_addons_gas],
    )

    # 6) Оформление заявки: amoCRM + GAS
    await agent.create_guideline(
        condition="Клиент готов оформить заявку на подключение",
        action=(
            "Собери данные: имя, телефон, ПОЛНЫЙ адрес ('address_full'), выбранный тариф (id, name, price), "
            "выбранные доп.услуги (строка), удобные дата и время подключения (например: «завтра в 15:00»).\n\n"
            "Затем по шагам:\n"
            "1) extract_zone_from_address(address_full) → zone\n"
            "2) parse_slot_ru(when_text) → slot_date, slot_time, timestamp_utc\n"
            "3) create_lead_amocrm(\n"
            "     pipeline='b2c',\n"
            "     contact={name, phone},\n"
            "     lead={\n"
            "       name: 'Подключение (СМИТ)', price: <tariff_price_rub>,\n"
            "       address_full, zone,\n"
            "       tariff_id, tariff_name, tariff_price_rub,\n"
            "       promo_3000, addons,\n"
            "       slot_date, slot_time,\n"
            "       source: 'inbound_chat', notes: <имя клиента>\n"
            "     }\n"
            "   ) → лид перейдет в статус PLAN (запланирована установка согласно B2C воронке), получи amo_contact_id, amo_lead_id\n"
            "4) append_lead_gas(\n"
            "     timestamp_utc, call_id='web-'+timestamp_utc,\n"
            "     phone, address_full, zone, tariff=tariff_name, price_rub=tariff_price_rub, addons,\n"
            "     slot_date, slot_time, engineer='—',\n"
            "     amo_contact_id, amo_lead_id,\n"
            "     source='inbound_chat', notes=<имя клиента>\n"
            "   )\n\n"
            "После успешной записи — подтверди:\n"
            "«<Имя>, спасибо, мы приняли вашу заявку. Подключение по адресу: <address_full> на тариф <tariff_name> "
            "<slot_date> <slot_time>. Ваш контактный номер <phone>. Вам скоро позвонит монтажник. "
            "Спасибо, что выбрали СМИТ. Всего хорошего.»"
        ),
        tools=[extract_zone_from_address, parse_slot_ru, create_lead_amocrm, append_lead_gas],
    )
