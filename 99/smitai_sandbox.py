#!/usr/bin/env python3
"""
Создает агента SMITAI и запускает Parlant Sandbox
"""

import asyncio
import os
from dotenv import load_dotenv

# Загружаем переменные окружения
load_dotenv()

# Настраиваем Parlant environment для plugin server (инструменты)
os.environ.setdefault("PARLANT_MODE", (os.getenv("PARLANT_MODE") or "embedded").strip().lower())
os.environ.setdefault("PARLANT_BASE_URL", os.getenv("PARLANT_BASE_URL") or "http://127.0.0.1:8800")
os.environ.setdefault("PARLANT_TOOLS_HOST", os.getenv("PARLANT_TOOLS_HOST") or "127.0.0.1")
os.environ.setdefault("PARLANT_TOOLS_PORT", os.getenv("PARLANT_TOOLS_PORT") or "8820")
if not os.getenv("PARLANT_TOOLS_PUBLIC_URL"):
    tools_host_public = os.getenv("PARLANT_TOOLS_PUBLIC_HOST") or os.getenv("PARLANT_TOOLS_HOST") or "127.0.0.1"
    os.environ["PARLANT_TOOLS_PUBLIC_URL"] = f"http://{tools_host_public}:{os.getenv('PARLANT_TOOLS_PORT')}"

print(f"[init] PluginServer bind -> {os.getenv('PARLANT_TOOLS_HOST')}:{os.getenv('PARLANT_TOOLS_PORT')}")
print(f"[init] PluginServer public -> {os.getenv('PARLANT_TOOLS_PUBLIC_URL')}")

import parlant.sdk as p
# Импортируем все инструменты для регистрации @p.tool
from tools_common import (
    fetch_billing_by_phone,
    check_outage_gas,
    check_address_gas,
    get_tariffs_gas,
    append_lead_gas,
    extract_zone_from_address,
    parse_slot_ru,
    get_addons_gas,
    get_working_hours,
    get_tariffs,
    check_address_availability,
    schedule_installation,
    schedule_callback,
    promise_payment,
    ping_router,
    create_freescout_ticket,
    create_lead_amocrm,  # добавляем недостающий
)

# Импортируем все сценарии
from scenario_entry import register_entry
from scenario_new_client import register_new_client
from scenario_support import register_support
from scenario_debt import register_debt
from scenario_blocked_promise import register_blocked_promise

AGENT_NAME = "SMITAI"

async def create_smitai_agent(server):
    """Создает агента SMITAI"""

    print(f"[create] Создание агента {AGENT_NAME}...")

    existing_agents = []
    try:
        if hasattr(server, 'list_agents'):
            existing_agents = await server.list_agents()
    except:
        pass

    agent = None
    for a in existing_agents:
        if getattr(a, 'name', '') == AGENT_NAME:
            agent = a
            print(f"[create] Агент {AGENT_NAME} уже существует: {agent.id}")
            break

    if not agent:
        # Создаем нового агента
        print(f"[create] Создаем нового агента {AGENT_NAME}...")
        agent = await server.create_agent(
            name=AGENT_NAME,
            description="Ассистент интернет-провайдера СМИТ для обработки звонков клиентов"
        )
        print(f"[create] Создан агент: {agent.id}")

    print(f"[create] Регистрация сценариев и инструментов...")

    # Регистрируем все сценарии
    await register_entry(agent)
    await register_new_client(agent)
    await register_support(agent)
    await register_debt(agent)
    await register_blocked_promise(agent)

    # Добавляем глоссарий
    try:
        await agent.create_term(name="Outage", description="Массовый сбой услуги по адресу клиента.")
        await agent.create_term(name="After Hours", description="После 20:00: предложить перезвонить в рабочее время.")
    except:
        pass

    print(f"[create] Агент {AGENT_NAME} готов!")
    return agent

async def main():
    """Основная функция"""

    print("[sandbox] Запуск Parlant Sandbox с агентом SMITAI...")

    # Создаем embedded сервер (plugin server запускается автоматически)
    async with p.Server() as server:
        # Создаем агента
        agent = await create_smitai_agent(server)

        print(f"\n=== SMITAI SANDBOX ===")
        print(f"Агент: {agent.name} (ID: {agent.id})")
        print(f"Веб-интерфейс: http://localhost:8800")
        print(f"Plugin server: http://localhost:8820")
        print(f"Для остановки нажмите Ctrl+C")
        print(f"=====================\n")

        # Держим сервер активным
        try:
            await asyncio.Event().wait()  # Ждем бесконечно
        except KeyboardInterrupt:
            print("\n[sandbox] Остановка сервера...")

if __name__ == "__main__":
    asyncio.run(main())