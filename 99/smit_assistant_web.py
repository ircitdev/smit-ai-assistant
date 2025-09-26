#!/usr/bin/env python3
"""
SMIT Assistant с веб-интерфейсом на порту 8800
Полнофункциональный сервер с загруженными сценариями, инструментами и логикой
"""

import os
import asyncio
import traceback
from contextlib import asynccontextmanager

from dotenv import load_dotenv
load_dotenv(".env")

# Parlant env - принудительно устанавливаем embedded режим
os.environ["PARLANT_MODE"] = "embedded"
os.environ.setdefault("PARLANT_BASE_URL", "http://127.0.0.1:8800")
os.environ.setdefault("PARLANT_TOOLS_HOST", "127.0.0.1")
os.environ.setdefault("PARLANT_TOOLS_PORT", "8820")
if not os.getenv("PARLANT_TOOLS_PUBLIC_URL"):
    tools_host_public = os.getenv("PARLANT_TOOLS_PUBLIC_HOST") or os.getenv("PARLANT_TOOLS_HOST") or "127.0.0.1"
    os.environ["PARLANT_TOOLS_PUBLIC_URL"] = f"http://{tools_host_public}:{os.getenv('PARLANT_TOOLS_PORT')}"

# Webhook server env
WEBHOOK_HOST = os.getenv("WEBHOOK_HOST", "0.0.0.0")
WEBHOOK_PORT = int(os.getenv("WEBHOOK_PORT", "8819"))

print(f"[init] PluginServer bind -> {os.getenv('PARLANT_TOOLS_HOST')}:{os.getenv('PARLANT_TOOLS_PORT')}")
print(f"[init] PluginServer public -> {os.getenv('PARLANT_TOOLS_PUBLIC_URL')}")
print(f"[init] Webhooks bind -> {WEBHOOK_HOST}:{WEBHOOK_PORT}")
print(f"[init] Веб-интерфейс будет доступен на: http://localhost:8800")

import parlant.sdk as p

# Импортируем все сценарии
from scenario_entry import register_entry
from scenario_new_client import register_new_client
from scenario_support import register_support
from scenario_debt import register_debt
from scenario_blocked_promise import register_blocked_promise

# Импортируем все инструменты (они автоматически регистрируются через @p.tool)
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
    create_lead_amocrm,
    amocrm_add_note_to_lead,
    amocrm_update_lead,
    amocrm_move_lead_to_support
)

AGENT_NAME = "SMITAI"

def env_required(name: str) -> str:
    val = os.getenv(name)
    if not val:
        raise RuntimeError(f"Отсутствует переменная окружения {name}. Проверьте .env")
    return val

async def add_glossary(agent: p.Agent):
    async def safe_term(n, d):
        try:
            await agent.create_term(name=n, description=d)
        except Exception as e:
            print(f"[warn] glossary term skipped: {n}: {e}")

    await safe_term("Outage", "Массовый сбой услуги по адресу клиента.")
    await safe_term("After Hours", "После 20:00: предложить перезвонить в рабочее время.")

async def find_agent_by_name(server: p.Server, name: str):
    candidates = []
    try:
        if hasattr(server, "list_agents"):
            res = await server.list_agents(); candidates.extend(res or [])
    except Exception as e:
        print(f"[info] server.list_agents() недоступен: {e}")
    try:
        ag_attr = getattr(server, "agents", None)
        if ag_attr is not None:
            list_method = getattr(ag_attr, "list", None)
            if callable(list_method):
                res = await list_method(); candidates.extend(res or [])
    except Exception as e:
        print(f"[info] server.agents.list() недоступен: {e}")

    seen, uniq = set(), []
    for a in candidates:
        a_id = getattr(a, "id", None)
        if a_id in seen: continue
        seen.add(a_id); uniq.append(a)

    for a in uniq:
        if (getattr(a, "name", "") or "").strip() == name:
            return a
    return None

async def get_or_create_agent(server: p.Server, name: str, description: str) -> p.Agent:
    existing = await find_agent_by_name(server, name)
    if existing:
        print(f"[ok] Найден существующий агент: {existing.id} ({name})")
        return existing
    print(f"[init] Агент '{name}' не найден. Создаю нового...")
    agent = await server.create_agent(name=name, description=description)
    print(f"[ok] Создан агент: {agent.id} ({name})")
    return agent

async def wire_scenarios(agent: p.Agent):
    """Регистрируем все сценарии согласно PROJECT_DOCS.md"""
    print(f"[init] Регистрация сценариев...")
    await register_entry(agent)
    await register_new_client(agent)
    await register_support(agent)
    await register_debt(agent)
    await register_blocked_promise(agent)
    print(f"[ok] Все сценарии зарегистрированы")

async def build_agent(server: p.Server) -> p.Agent:
    """Создаем полнофункционального агента SMITAI с всеми компонентами"""
    agent = await get_or_create_agent(
        server,
        AGENT_NAME,
        "Ассистент провайдера СМИТ: новый клиент, подбор тарифов/доп.услуг, поддержка и долги.",
    )
    await wire_scenarios(agent)
    await add_glossary(agent)
    return agent

async def main():
    """Запуск полнофункционального SMIT сервера с веб-интерфейсом"""

    print("[init] Запуск полнофункционального SMIT Assistant с веб-интерфейсом...")
    print("[init] Загружаю встроенный Parlant-сервер с веб-UI...")

    try:
        # Создаем embedded сервер с веб-интерфейсом
        async with p.Server() as server:
            print("[ok] Embedded Parlant запущен с веб-интерфейсом.")

            # Создаем и настраиваем агента SMITAI
            agent = await build_agent(server)

            print(f"\n=== SMITAI WEB SERVER ===")
            print(f"✅ Агент: {agent.name} (ID: {agent.id})")
            print(f"✅ Все сценарии загружены из scenario_*.py")
            print(f"✅ Все инструменты загружены из tools_common.py")
            print(f"✅ Логика работы по PROJECT_DOCS.md")
            print(f"🌐 Веб-интерфейс: http://localhost:8800")
            print(f"🔧 PluginServer: {os.getenv('PARLANT_TOOLS_PUBLIC_URL')}")
            print(f"📋 Для остановки нажмите Ctrl+C")
            print(f"========================\n")

            # Держим сервер активным
            try:
                await asyncio.Event().wait()  # Ждем бесконечно
            except KeyboardInterrupt:
                print("\n[shutdown] Остановка SMIT Assistant...")

    except Exception as e:
        print(f"❌ Ошибка запуска сервера: {e}")
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(main())