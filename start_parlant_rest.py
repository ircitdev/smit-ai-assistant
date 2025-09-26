#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
SMITAI API Server — v1.8.0
- /execute_tool: поддержка функций, возвращающих awaitable
- Авто-подключение к Parlant REST; fallback чат через OpenAI при CHAT_BACKEND=openai
"""

import os
import json
import asyncio
import inspect
import traceback
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, Any, List, Optional, AsyncGenerator

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Request, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from starlette.responses import StreamingResponse
from pydantic import BaseModel
import uvicorn
import httpx

# ========= ENV =========
load_dotenv()

API_HOST = os.getenv("BACKEND_HOST", "127.0.0.1")
API_PORT = int(os.getenv("BACKEND_PORT", "8803"))

PARLANT_BASE_URL = os.getenv("PARLANT_BASE_URL", "http://127.0.0.1:8800").rstrip("/")
AGENT_NAME = os.getenv("SMIT_AGENT_NAME", "SMITAI")

# Чат-бэкенд: 'parlant' (по умолчанию) или 'openai'
CHAT_BACKEND = os.getenv("CHAT_BACKEND", "parlant").lower()
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-4o-mini")

print(f"[api] API will run at http://{API_HOST}:{API_PORT}")
print(f"[api] Parlant REST base: {PARLANT_BASE_URL}")
print(f"[api] Chat backend pref: {CHAT_BACKEND}")

# ========= КЛИЕНТ PARLANT REST =========
class ParlantREST:
    def __init__(self, base_url: str):
        self.base = base_url

    async def health(self, client: httpx.AsyncClient) -> bool:
        try:
            r = await client.get(f"{self.base}/healthz", timeout=2.0)
            if r.status_code == 200:
                return True
        except Exception:
            pass
        try:
            r = await client.get(f"{self.base}/", timeout=2.0)
            return r.status_code < 500
        except Exception:
            return False

    async def list_agents(self, client: httpx.AsyncClient) -> List[Dict[str, Any]]:
        r = await client.get(f"{self.base}/agents", timeout=5.0)
        r.raise_for_status()
        data = r.json()
        if isinstance(data, dict) and "agents" in data:
            return data["agents"]
        if isinstance(data, list):
            return data
        return []

    async def create_agent(self, client: httpx.AsyncClient, name: str, description: str) -> Dict[str, Any]:
        payload = {"name": name, "description": description}
        r = await client.post(f"{self.base}/agents", json=payload, timeout=10.0)
        r.raise_for_status()
        return r.json()

    async def list_sessions(self, client: httpx.AsyncClient, agent_id: str, customer_id: str) -> List[Dict[str, Any]]:
        params = {"agent_id": agent_id, "customer_id": customer_id}
        r = await client.get(f"{self.base}/sessions", params=params, timeout=5.0)
        r.raise_for_status()
        data = r.json()
        if isinstance(data, dict) and "sessions" in data:
            return data["sessions"]
        if isinstance(data, list):
            return data
        return []

    async def create_session(self, client: httpx.AsyncClient, agent_id: str, customer_id: str, title: str) -> Dict[str, Any]:
        payload = {"agent_id": agent_id, "customer_id": customer_id, "title": title}
        r = await client.post(f"{self.base}/sessions", json=payload, timeout=8.0)
        r.raise_for_status()
        return r.json()

    async def create_event(self, client: httpx.AsyncClient, session_id: str, kind: str, source: str, message: str) -> Dict[str, Any]:
        payload = {"kind": kind, "source": source, "message": message}
        r = await client.post(f"{self.base}/sessions/{session_id}/events", json=payload, timeout=10.0)
        r.raise_for_status()
        return r.json()

    async def list_events(
        self,
        client: httpx.AsyncClient,
        session_id: str,
        kinds: str,
        source: str,
        min_offset: int,
        wait_for_data: int = 20,
    ) -> List[Dict[str, Any]]:
        params = {"kinds": kinds, "source": source, "min_offset": min_offset, "wait_for_data": wait_for_data}
        r = await client.get(f"{self.base}/sessions/{session_id}/events", params=params, timeout=wait_for_data + 5)
        r.raise_for_status()
        data = r.json()
        if isinstance(data, dict) and "events" in data:
            return data["events"]
        if isinstance(data, list):
            return data
        return []

parlant = ParlantREST(PARLANT_BASE_URL)

# ========= ИНСТРУМЕНТЫ =========
TOOLS: List[str] = [
    "fetch_billing_by_phone",
    "check_outage_gas",
    "check_address_gas",
    "get_tariffs_gas",
    "append_lead_gas",
    "extract_zone_from_address",
    "parse_slot_ru",
    "get_addons_gas",
    "get_working_hours",
    "get_tariffs",
    "check_address_availability",
    "schedule_installation",
    "schedule_callback",
    "promise_payment",
    "ping_router",
    "create_freescout_ticket",
    "create_lead_amocrm",
]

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
)

TOOLS_MAP = {
    "fetch_billing_by_phone": fetch_billing_by_phone,
    "check_outage_gas": check_outage_gas,
    "check_address_gas": check_address_gas,
    "get_tariffs_gas": get_tariffs_gas,
    "append_lead_gas": append_lead_gas,
    "extract_zone_from_address": extract_zone_from_address,
    "parse_slot_ru": parse_slot_ru,
    "get_addons_gas": get_addons_gas,
    "get_working_hours": get_working_hours,
    "get_tariffs": get_tariffs,
    "check_address_availability": check_address_availability,
    "schedule_installation": schedule_installation,
    "schedule_callback": schedule_callback,
    "promise_payment": promise_payment,
    "ping_router": ping_router,
    "create_freescout_ticket": create_freescout_ticket,
    "create_lead_amocrm": create_lead_amocrm,
}

# ========= FASTAPI =========
app = FastAPI(title="SMITAI API Server", version="1.8.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[],
    allow_origin_regex=r"http://(localhost|127\.0\.0\.1)(:\d+)?$",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["*"],
)

# ========= СТАТИКА =========
static_dir = Path(__file__).parent / "chat"
if static_dir.exists():
    app.mount("/ui", StaticFiles(directory=str(static_dir), html=True), name="static")
    print(f"[api] Static UI mounted: http://{API_HOST}:{API_PORT}/ui/smitai_chat_working.html")

# ========= МОДЕЛИ =========
class ChatMessage(BaseModel):
    message: str
    customer_id: str = "web_user"

class ChatResponse(BaseModel):
    response: str
    session_id: str
    agent_id: str

class ExecReq(BaseModel):
    tool: str
    params: Dict[str, Any] = {}

# ========= ГЛОБАЛ =========
agent_id: Optional[str] = None
sessions_cache: Dict[str, str] = {}

# ========= ВСПОМОГАТЕЛЬНОЕ =========
class ToolContext(dict):
    """context.attr и context['attr'] — одно и то же."""
    def __getattr__(self, k):  # type: ignore
        return self.get(k)
    def __setattr__(self, k, v):  # type: ignore
        self[k] = v

def _mini_logger(level: str, *parts: Any):
    ts = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    msg = " ".join(str(p) for p in parts)
    print(f"{ts} [{level}] {msg}")

async def check_parlant_ready() -> (bool, Optional[str]):
    async with httpx.AsyncClient() as hx:
        ok = await parlant.health(hx)
        if ok:
            return True, None
        return False, f"Parlant REST ({PARLANT_BASE_URL}) недоступен. Запустите: python start_parlant_rest.py"

# ---------- OpenAI fallback ----------
async def openai_chat(prompt: str) -> (Optional[str], Optional[str]):
    if not OPENAI_API_KEY:
        return None, "OPENAI_API_KEY не задан. Установите переменную окружения."
    url = "https://api.openai.com/v1/chat/completions"
    headers = {
        "Authorization": f"Bearer {OPENAI_API_KEY}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": OPENAI_MODEL,
        "messages": [
            {"role": "system", "content": "You are SMITAI, a helpful assistant for an ISP call center. Answer briefly and clearly."},
            {"role": "user", "content": prompt},
        ],
        "temperature": 0.2,
        "max_tokens": 500,
    }
    try:
        async with httpx.AsyncClient(timeout=30.0) as hx:
            r = await hx.post(url, headers=headers, json=payload)
            r.raise_for_status()
            data = r.json()
            text = (data.get("choices") or [{}])[0].get("message", {}).get("content") or ""
            return text.strip() or "Пустой ответ.", None
    except httpx.HTTPError as e:
        return None, f"Ошибка OpenAI HTTP: {e}"
    except Exception as e:
        return None, f"Ошибка OpenAI: {e}"

async def ensure_agent() -> (Optional[str], Optional[str]):
    global agent_id
    if agent_id:
        return agent_id, None

    async with httpx.AsyncClient() as hx:
        if not await parlant.health(hx):
            return None, f"Parlant REST ({PARLANT_BASE_URL}) недоступен. Запустите: python start_parlant_rest.py"
        try:
            agents = await parlant.list_agents(hx)
            for a in agents:
                if (a.get("name") or "").strip() == AGENT_NAME:
                    agent_id = a.get("id")
                    break
            if not agent_id:
                created = await parlant.create_agent(hx, AGENT_NAME, "Ассистент интернет-провайдера СМИТ")
                agent_id = created.get("id")
            if not agent_id:
                return None, "Не удалось получить/создать агент SMITAI"
            return agent_id, None
        except httpx.HTTPError as e:
            return None, f"Ошибка REST при доступе к Parlant: {str(e)}"
        except Exception as e:
            return None, f"Не удалось инициализировать агента: {str(e)}"

async def get_or_create_session_id(customer_id: str) -> (Optional[str], Optional[str]):
    global sessions_cache, agent_id
    aid, err = await ensure_agent()
    if err:
        return None, err

    key = f"{customer_id}|{aid}"
    if key in sessions_cache:
        return sessions_cache[key], None

    async with httpx.AsyncClient() as hx:
        try:
            found = await parlant.list_sessions(hx, agent_id=aid, customer_id=customer_id)
            if found:
                sid = (found[0].get("id") if isinstance(found[0], dict) else None) or None
                if sid:
                    sessions_cache[key] = sid
                    return sid, None
            created = await parlant.create_session(hx, agent_id=aid, customer_id=customer_id, title=f"Web chat: {customer_id}")
            sid = created.get("id")
            if not sid:
                return None, "Не удалось создать сессию"
            sessions_cache[key] = sid
            return sid, None
        except httpx.HTTPError as e:
            return None, f"Ошибка REST при работе с сессиями: {str(e)}"
        except Exception as e:
            return None, f"Не удалось создать/получить сессию: {str(e)}"

async def send_customer_and_wait(session_id: str, text: str, timeout_sec: int = 60) -> (Optional[str], Optional[str]):
    async with httpx.AsyncClient() as hx:
        try:
            cust_event = await parlant.create_event(hx, session_id, "message", "customer", text)
            min_offset = cust_event.get("offset", 0)
            events = await parlant.list_events(
                hx, session_id, kinds="message", source="ai_agent", min_offset=min_offset, wait_for_data=timeout_sec
            )
            if events:
                first = events[0]
                reply = first.get("message")
                return reply or "Пустой ответ", None
            return "Извините, сейчас нет ответа. Попробуйте ещё раз.", None
        except httpx.HTTPError as e:
            return None, f"Ошибка REST при получении ответа: {str(e)}"
        except Exception as e:
            return None, f"Не удалось получить ответ: {str(e)}"

async def sse_gen(request: Request, message: str, customer_id: str) -> AsyncGenerator[bytes, None]:
    # 1) Пытаемся Parlant
    parlant_ok, parlant_err = await check_parlant_ready()
    if parlant_ok:
        sid, serr = await get_or_create_session_id(customer_id)
        if serr:
            yield f"event: error\ndata: {serr}\n\n".encode("utf-8")
            yield b"event: done\ndata: end\n\n"; return
        reply, rerr = await send_customer_and_wait(sid, message, timeout_sec=60)
        if rerr:
            yield f"event: error\ndata: {rerr}\n\n".encode("utf-8")
        else:
            data = (reply or "").replace("\r", "").replace("\n", "\\n")
            yield f"event: message\ndata: {data}\n\n".encode("utf-8")
        yield b"event: done\ndata: end\n\n"; return

    # 2) Нет Parlant — fallback?
    if CHAT_BACKEND == "openai":
        reply, err = await openai_chat(message)
        if err:
            yield f"event: error\ndata: {err}\n\n".encode("utf-8")
        else:
            data = (reply or "").replace("\r", "").replace("\n", "\\n")
            yield f"event: message\ndata: {data}\n\n".encode("utf-8")
        yield b"event: done\ndata: end\n\n"; return

    # 3) Нет fallback — дружелюбная ошибка
    yield f"event: error\ndata: Parlant REST ({PARLANT_BASE_URL}) недоступен. Запустите: python start_parlant_rest.py\n\n".encode("utf-8")
    yield b"event: done\ndata: end\n\n"

# ========= РОУТЫ БАЗОВЫЕ =========
@app.get("/")
async def root():
    return {"message": "SMITAI API Server", "agent_name": AGENT_NAME, "ui": f"http://{API_HOST}:{API_PORT}/ui/smitai_chat_working.html"}

@app.get("/healthz")
async def healthz():
    return {"ok": True}

@app.get("/ping")
async def ping():
    return {"pong": True}

@app.get("/tools")
async def tools():
    return {"tools": TOOLS, "count": len(TOOLS)}

def status_payload(parlant_ok: bool, parlant_error: Optional[str]) -> Dict[str, Any]:
    active_backend = "parlant" if parlant_ok else (CHAT_BACKEND if CHAT_BACKEND in ("openai",) else "unavailable")
    return {
        "status": "running",
        "agent_name": AGENT_NAME,
        "agent_id": agent_id,
        "sessions_count": len(sessions_cache),
        "tools": TOOLS,
        "endpoint": f"http://{API_HOST}:{API_PORT}",
        "chat_backend": active_backend,
        "parlant_rest": {"ok": parlant_ok, "base_url": PARLANT_BASE_URL, "error": parlant_error},
    }

@app.get("/status")
async def status():
    ok, err = await check_parlant_ready()
    if ok and not agent_id:
        await ensure_agent()
    return status_payload(ok, err)

@app.get("/ui/tools")
async def ui_tools():
    return await tools()

@app.get("/ui/status")
async def ui_status():
    return await status()

# ========= /execute_tool =========
class ExecReq(BaseModel):
    tool: str
    params: Dict[str, Any] = {}

def _json_friendly(obj: Any) -> Any:
    try:
        json.dumps(obj, default=str)
        return obj
    except Exception:
        return str(obj)

@app.post("/execute_tool")
async def execute_tool(req: ExecReq):
    name = (req.tool or "").strip()
    if name not in TOOLS_MAP:
        return {"success": False, "error": f"Неизвестный инструмент: {name}"}

    fn = TOOLS_MAP[name]
    context = ToolContext(env=dict(os.environ), now=datetime.now(timezone.utc).isoformat(), logger=_mini_logger)

    try:
        sig = inspect.signature(fn)
        params = req.params or {}
        accepts_kwargs = any(p.kind == inspect.Parameter.VAR_KEYWORD for p in sig.parameters.values())

        # Базовые kwargs (если нет **kwargs — оставим только известные)
        call_kwargs: Dict[str, Any] = {}
        for k, v in params.items():
            if accepts_kwargs or k in sig.parameters:
                call_kwargs[k] = v

        async def _call(fn, *args, **kwargs):
            try:
                res = fn(*args, **kwargs)
                if inspect.isawaitable(res):
                    res = await res
                return res, None
            except Exception as e:
                return None, e

        # 1) context как keyword (если функция его принимает или есть **kwargs)
        if ("context" in sig.parameters) or accepts_kwargs:
            res, err = await _call(fn, **{**call_kwargs, "context": context})
            if err is None:
                return {"success": True, "tool": name, "data": _json_friendly(res)}

        # 2) context первым позиционным
        res, err = await _call(fn, context, **call_kwargs)
        if err is None:
            return {"success": True, "tool": name, "data": _json_friendly(res)}

        # 3) попробуем вовсе без context
        res, err2 = await _call(fn, **call_kwargs)
        if err2 is None:
            return {"success": True, "tool": name, "data": _json_friendly(res)}

        tb = traceback.format_exc(limit=3)
        return {"success": False, "error": f"Ошибка выполнения {name}: {type(err2).__name__}: {err2}", "trace": tb}

    except Exception as e:
        tb = traceback.format_exc(limit=3)
        return {"success": False, "error": f"Ошибка выполнения {name}: {e.__class__.__name__}: {e}", "trace": tb}

# ========= ЧАТ (sync) =========
@app.post("/chat", response_model=ChatResponse)
async def chat(msg: ChatMessage):
    # сначала пробуем Parlant
    ok, err = await check_parlant_ready()
    if ok:
        sid, serr = await get_or_create_session_id(msg.customer_id)
        if serr:
            raise HTTPException(status_code=500, detail=serr)
        reply, rerr = await send_customer_and_wait(sid, msg.message, timeout_sec=60)
        if rerr:
            raise HTTPException(status_code=500, detail=rerr)
        return ChatResponse(response=reply or "", session_id=sid, agent_id=agent_id or "")

    # иначе — fallback
    if CHAT_BACKEND == "openai":
        reply, ferr = await openai_chat(msg.message)
        if ferr:
            raise HTTPException(status_code=503, detail=ferr)
        return ChatResponse(response=reply or "", session_id="", agent_id=agent_id or "")
    else:
        raise HTTPException(status_code=503, detail=err or "Parlant REST недоступен")

# ========= ЧАТ (SSE) =========
@app.get("/chat/stream")
async def chat_stream_get(request: Request, message: str, customer_id: str = "web_user"):
    return StreamingResponse(sse_gen(request, message, customer_id), media_type="text/event-stream")

@app.post("/chat/stream")
async def chat_stream_post(request: Request, payload: ChatMessage):
    return StreamingResponse(sse_gen(request, payload.message, payload.customer_id), media_type="text/event-stream")

# ========= ЧАТ (WebSocket) =========
@app.websocket("/ws/chat")
async def ws_chat(ws: WebSocket):
    await ws.accept()
    current_customer = "ws_user"
    try:
        ok, err = await check_parlant_ready()
        await ws.send_text(json.dumps({"type": "ready", "parlant_ok": ok, "error": err, "agent_id": agent_id}))
        while True:
            raw = await ws.receive_text()
            try:
                data = json.loads(raw)
            except Exception:
                await ws.send_text(json.dumps({"type": "error", "error": "bad-json"}))
                continue

            msg = (data.get("message") or "").strip()
            customer_id = (data.get("customer_id") or current_customer).strip() or "ws_user"

            if msg.lower() == "reset":
                keys = [k for k in list(sessions_cache.keys()) if k.startswith(f"{customer_id}|")]
                for k in keys:
                    sessions_cache.pop(k, None)
                await ws.send_text(json.dumps({"type": "reset", "customer_id": customer_id, "removed": len(keys)}))
                continue

            if not msg:
                await ws.send_text(json.dumps({"type": "error", "error": "empty-message"}))
                continue

            ok, err = await check_parlant_ready()
            if ok:
                sid, serr = await get_or_create_session_id(customer_id)
                if serr:
                    await ws.send_text(json.dumps({"type": "error", "error": serr}))
                    continue
                reply, rerr = await send_customer_and_wait(sid, msg, timeout_sec=60)
                if rerr:
                    await ws.send_text(json.dumps({"type": "error", "error": rerr}))
                else:
                    await ws.send_text(json.dumps({
                        "type": "message",
                        "customer_id": customer_id,
                        "session_id": sid,
                        "agent_id": agent_id,
                        "text": reply or "",
                    }))
            elif CHAT_BACKEND == "openai":
                reply, ferr = await openai_chat(msg)
                if ferr:
                    await ws.send_text(json.dumps({"type": "error", "error": ferr}))
                else:
                    await ws.send_text(json.dumps({
                        "type": "message",
                        "customer_id": customer_id,
                        "session_id": "",
                        "agent_id": agent_id,
                        "text": reply or "",
                    }))
            else:
                await ws.send_text(json.dumps({"type": "error", "error": err or "Parlant недоступен"}))
    except WebSocketDisconnect:
        return
    except Exception as e:
        try:
            await ws.send_text(json.dumps({"type": "error", "error": str(e)}))
        except Exception:
            pass
        return

# ========= СЕССИИ =========
@app.get("/sessions")
async def list_sessions():
    return {"sessions": list(sessions_cache.keys()), "count": len(sessions_cache)}

@app.delete("/reset_session")
async def reset_session(customer_id: Optional[str] = None):
    removed = 0
    if customer_id:
        for k in [k for k in list(sessions_cache.keys()) if k.startswith(f"{customer_id}|")]:
            sessions_cache.pop(k, None); removed += 1
    else:
        removed = len(sessions_cache); sessions_cache.clear()
    return {"ok": True, "removed": removed}

@app.delete("/reset_all_sessions")
async def reset_all_sessions():
    removed = len(sessions_cache); sessions_cache.clear()
    return {"ok": True, "removed": removed}

@app.delete("/sessions/{session_key}")
async def delete_session(session_key: str):
    if session_key in sessions_cache:
        del sessions_cache[session_key]
        return {"message": f"Session {session_key} deleted"}
    raise HTTPException(status_code=404, detail="Session not found")

# ========= MAIN =========
if __name__ == "__main__":
    print(f"[api] Запуск SMITAI API сервера на {API_HOST}:{API_PORT} ...")
    uvicorn.run(app, host=API_HOST, port=API_PORT)
