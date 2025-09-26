# smit_assistant_new.py
# Обновленная архитектура SMIT AI Assistant с четкой схемой сценариев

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
os.environ.setdefault("PARLANT_TOOLS_PORT", os.getenv("PARLANT_TOOLS_PORT") or "8821")
if not os.getenv("PARLANT_TOOLS_PUBLIC_URL"):
    tools_host_public = os.getenv("PARLANT_TOOLS_PUBLIC_HOST") or os.getenv("PARLANT_TOOLS_HOST") or "127.0.0.1"
    os.environ["PARLANT_TOOLS_PUBLIC_URL"] = f"http://{tools_host_public}:{os.getenv('PARLANT_TOOLS_PORT')}"

# Webhook server env
WEBHOOK_HOST = os.getenv("WEBHOOK_HOST", "0.0.0.0")
WEBHOOK_PORT = int(os.getenv("WEBHOOK_PORT", "8831"))
FREESCOUT_WEBHOOK_SECRET = os.getenv("FREESCOUT_WEBHOOK_SECRET", "")

print(f"[init] PluginServer bind -> {os.getenv('PARLANT_TOOLS_HOST')}:{os.getenv('PARLANT_TOOLS_PORT')}")
print(f"[init] PluginServer public -> {os.getenv('PARLANT_TOOLS_PUBLIC_URL')}")
print(f"[init] Webhooks bind -> {WEBHOOK_HOST}:{WEBHOOK_PORT}")

import parlant.sdk as p

# Импортируем обновленные сценарии
from scenario_entry_new import register_entry
from scenario_new_client_updated import register_new_client
from scenario_support_updated import register_support
from scenario_debt_updated import register_debt
from scenario_blocked_promise import register_blocked_promise

# Инструменты остаются те же
from tools_common import *

AGENT_NAME = "SMITAI-NEW"

# Utilities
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
    await safe_term("Триггерная фраза", "Специальная фраза для активации сценария.")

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
    """Подключаем все сценарии в правильном порядке"""
    print("[init] Регистрация сценариев...")
    await register_entry(agent)
    await register_new_client(agent)
    await register_support(agent)
    await register_debt(agent)
    await register_blocked_promise(agent)
    print("[ok] Все сценарии зарегистрированы")

async def build_agent(server: p.Server) -> p.Agent:
    agent = await get_or_create_agent(
        server,
        AGENT_NAME,
        "СМИТ AI Assistant - Новая архитектура с четкими сценариями: вход -> биллинг -> развилка (новый клиент/долги/поддержка)",
    )
    await wire_scenarios(agent)
    await add_glossary(agent)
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

# Webhook server
async def start_webhook_server():
    """FastAPI сервер для приёма вебхуков FreeScout"""
    try:
        from fastapi import FastAPI, Request, Response, status
        import uvicorn
    except Exception as e:
        print(f"[warn] FastAPI/uvicorn недоступны: {e}")
        return

    app = FastAPI(title="SMITAI-NEW Webhooks")

    @app.post("/webhooks/freescout")
    async def freescout_webhook(req: Request):
        secret = req.headers.get("X-Webhook-Secret") or req.headers.get("X-Freescout-Secret") or ""
        if FREESCOUT_WEBHOOK_SECRET and secret != FREESCOUT_WEBHOOK_SECRET:
            return Response(status_code=status.HTTP_401_UNAUTHORIZED)
        try:
            payload = await req.json()
        except Exception:
            payload = {"raw": (await req.body()).decode(errors="ignore")}
        print("[webhook] FreeScout:", payload)
        return {"ok": True}

    config = uvicorn.Config(app, host=WEBHOOK_HOST, port=WEBHOOK_PORT, log_level="info")
    server = uvicorn.Server(config)
    await server.serve()

# MAIN
async def main():
    os.environ["OPENAI_API_KEY"] = env_required("OPENAI_API_KEY")
    gs_link = env_required("GOOGLE_SHEETS_LINK")
    print(f"[init] GOOGLE_SHEETS_LINK = {gs_link}")

    async with get_server_context() as server:
        print("[init] Создаю/настраиваю агента с новой архитектурой сценариев…")
        agent = await build_agent(server)
        print(f"[ok] Агент готов: id={agent.id}, name={getattr(agent, 'name', '?')}")

        # запускаем вебхуки параллельно
        webhook_task = asyncio.create_task(start_webhook_server())

        print("\n" + "="*60)
        print("🎯 SMIT AI Assistant - Новая архитектура запущена!")
        print("="*60)
        print("📋 Сценарии:")
        print("   • Вход и биллинг → scenario_entry_new.py")
        print("   • Новые клиенты → scenario_new_client_updated.py") 
        print("   • Техподдержка → scenario_support_updated.py")
        print("   • Долги → scenario_debt_updated.py")
        print("   • Блокировка/обещания → scenario_blocked_promise.py")
        print()
        print("🔧 Интеграции:")
        print("   • Биллинг СМИТ → bill.smit34.ru")
        print("   • Google Apps Script → адреса, тарифы, лиды")
        print("   • amoCRM → управление лидами")
        print("   • FreeScout → тикеты поддержки")
        print()
        print("🌐 Веб-интерфейс:")
        print("   • Parlant Playground/Web-UI")
        print(f"   • Вебхуки: http://{WEBHOOK_HOST}:{WEBHOOK_PORT}/webhooks/freescout")
        print()
        print("⚡ Готов к работе! Нажмите Ctrl+C для выхода.")
        print("="*60)

        try:
            await asyncio.Event().wait()
        except asyncio.CancelledError:
            pass
        finally:
            webhook_task.cancel()
            try:
                await webhook_task
            except Exception:
                pass

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n[exit] Завершено пользователем (Ctrl+C).")
    except Exception:
        print("[fatal] Не удалось запустить ассистента.")
        traceback.print_exc()