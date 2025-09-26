# smit_assistant_demo.py
# Демо-версия с исправленной архитектурой и без проблем с ToolContext

import os
import asyncio
import traceback
from contextlib import asynccontextmanager

from dotenv import load_dotenv
load_dotenv(".env")

# Parlant env
os.environ.setdefault("PARLANT_MODE", (os.getenv("PARLANT_MODE") or "embedded").strip().lower())
os.environ.setdefault("PARLANT_BASE_URL", os.getenv("PARLANT_BASE_URL") or "http://127.0.0.1:8800")
os.environ.setdefault("PARLANT_TOOLS_HOST", os.getenv("PARLANT_TOOLS_HOST") or "127.0.0.1")
os.environ.setdefault("PARLANT_TOOLS_PORT", os.getenv("PARLANT_TOOLS_PORT") or "8825")
if not os.getenv("PARLANT_TOOLS_PUBLIC_URL"):
    tools_host_public = os.getenv("PARLANT_TOOLS_PUBLIC_HOST") or os.getenv("PARLANT_TOOLS_HOST") or "127.0.0.1"
    os.environ["PARLANT_TOOLS_PUBLIC_URL"] = f"http://{tools_host_public}:{os.getenv('PARLANT_TOOLS_PORT')}"

# Webhook server env
WEBHOOK_HOST = os.getenv("WEBHOOK_HOST", "0.0.0.0")
WEBHOOK_PORT = int(os.getenv("WEBHOOK_PORT", "8835"))

print(f"[init] PluginServer bind -> {os.getenv('PARLANT_TOOLS_HOST')}:{os.getenv('PARLANT_TOOLS_PORT')}")
print(f"[init] PluginServer public -> {os.getenv('PARLANT_TOOLS_PUBLIC_URL')}")
print(f"[init] Webhooks bind -> {WEBHOOK_HOST}:{WEBHOOK_PORT}")

import parlant.sdk as p

# Импортируем упрощенные сценарии
from scenario_entry_simple import register_entry
from scenario_new_client_simple import register_new_client

# Упрощенные сценарии долгов и поддержки
async def register_debt(agent: p.Agent):
    await agent.create_guideline(
        condition='Произнесена фраза "Клиент с долгом"',
        action="Объясни про задолженность и предложи оплату или обещанный платёж.",
    )

async def register_support(agent: p.Agent):
    await agent.create_guideline(
        condition='Произнесена фраза "Поддержка"',
        action="Выясни проблему и предложи диагностику или создание тикета.",
    )

# Инструменты остаются те же, но из tools_simple
from tools_simple import *

AGENT_NAME = "SMITAI-FRESH"

# Utilities
def env_required(name: str) -> str:
    val = os.getenv(name)
    if not val:
        raise RuntimeError(f"Отсутствует переменная окружения {name}. Проверьте .env")
    return val

async def find_agent_by_name(server: p.Server, name: str):
    candidates = []
    try:
        if hasattr(server, "list_agents"):
            res = await server.list_agents()
            candidates.extend(res or [])
    except Exception as e:
        print(f"[info] server.list_agents() недоступен: {e}")
    
    for a in candidates:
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
    print("[init] Регистрация сценариев...")
    await register_entry(agent)
    await register_new_client(agent)
    await register_support(agent)
    await register_debt(agent)
    print("[ok] Все сценарии зарегистрированы")

async def build_agent(server: p.Server) -> p.Agent:
    agent = await get_or_create_agent(
        server,
        AGENT_NAME,
        "СМИТ AI Assistant - Демо с исправленной архитектурой: вход -> биллинг -> развилка",
    )
    await wire_scenarios(agent)
    return agent

# Server context
@asynccontextmanager
async def get_server_context():
    mode = (os.getenv("PARLANT_MODE") or "embedded").strip().lower()
    base_url = os.getenv("PARLANT_BASE_URL")

    if mode == "remote":
        client_cls = getattr(p, "Client", None)
        if client_cls is None:
            print("[warn] PARLANT_MODE=remote, но SDK не содержит p.Client. Переходим на embedded.")
        else:
            print(f"[init] Подключаюсь к внешнему Parlant: {base_url or '(по умолчанию)'}")
            client = client_cls(base_url=base_url) if base_url else client_cls()
            async with client as server_like:
                yield server_like
                return

    print("[init] Запускаю встроенный Parlant-сервер (embedded)…")
    async with p.Server() as server:
        print("[ok] Embedded Parlant запущен.")
        yield server

# MAIN
async def main():
    os.environ["OPENAI_API_KEY"] = env_required("OPENAI_API_KEY")
    gs_link = env_required("GOOGLE_SHEETS_LINK")
    print(f"[init] GOOGLE_SHEETS_LINK = {gs_link}")

    async with get_server_context() as server:
        print("[init] Создаю/настраиваю агента с ИСПРАВЛЕННОЙ архитектурой сценариев…")
        agent = await build_agent(server)
        print(f"[ok] Агент готов: id={agent.id}, name={getattr(agent, 'name', '?')}")

        print("\n" + "="*60)
        print("🎯 SMIT AI Assistant - ИСПРАВЛЕННАЯ АРХИТЕКТУРА!")
        print("="*60)
        print("📋 Сценарии:")
        print("   • Вход и биллинг → scenario_entry_simple.py")
        print("   • Новые клиенты → scenario_new_client_simple.py") 
        print("   • Техподдержка → базовый сценарий")
        print("   • Долги → базовый сценарий")
        print()
        print("🔧 Инструменты: tools_simple.py (без ToolContext проблем)")
        print()
        print("⚡ ГОТОВ К ТЕСТИРОВАНИЮ! Используйте Parlant Web UI")
        print("="*60)

        try:
            await asyncio.Event().wait()
        except asyncio.CancelledError:
            pass

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n[exit] Завершено пользователем (Ctrl+C).")
    except Exception:
        print("[fatal] Не удалось запустить ассистента.")
        traceback.print_exc()