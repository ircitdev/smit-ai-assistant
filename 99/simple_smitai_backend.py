#!/usr/bin/env python3
"""
Простой backend для демонстрации вызова @p.tool
- CORS/OPTIONS
- /healthz, /status (с tools-массивом), /tools
- POST /execute_tool
- env BACKEND_HOST/BACKEND_PORT (по умолчанию 127.0.0.1:8803)
"""

import asyncio
import json
import os
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse
from dotenv import load_dotenv

load_dotenv()

import parlant.sdk as p
from tools_common import (
    fetch_billing_by_phone,
    check_outage_gas,
    check_address_gas,
    get_tariffs_gas,
    promise_payment,
    ping_router,
    create_freescout_ticket,
    create_lead_amocrm,
)

TOOLS = [
    "fetch_billing_by_phone",
    "check_outage_gas",
    "check_address_gas",
    "get_tariffs_gas",
    "promise_payment",
    "ping_router",
    "create_freescout_ticket",
    "create_lead_amocrm",
]

BACKEND_HOST = os.getenv("BACKEND_HOST", "127.0.0.1")
BACKEND_PORT = int(os.getenv("BACKEND_PORT", "8803"))

def respond_json(handler: BaseHTTPRequestHandler, code: int, payload: dict):
    body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    handler.send_response(code)
    handler.send_header("Content-Type", "application/json; charset=utf-8")
    handler.send_header("Access-Control-Allow-Origin", "*")  # простая CORS-политика
    handler.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
    handler.send_header("Access-Control-Allow-Headers", "Content-Type, Authorization")
    handler.send_header("Content-Length", str(len(body)))
    handler.end_headers()
    handler.wfile.write(body)

class SMITAIHandler(BaseHTTPRequestHandler):
    def do_OPTIONS(self):
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type, Authorization")
        self.send_header("Access-Control-Max-Age", "3600")
        self.end_headers()

    def do_GET(self):
        path = urlparse(self.path).path
        if path == "/":
            respond_json(self, 200, {
                "message": "SMITAI Simple Backend",
                "ui_hint": f"http://{BACKEND_HOST}:{BACKEND_PORT}",
            })
        elif path == "/healthz":
            respond_json(self, 200, {"ok": True})
        elif path == "/tools":
            respond_json(self, 200, {"tools": TOOLS, "count": len(TOOLS)})
        elif path == "/status":
            respond_json(self, 200, {
                "status": "running",
                "message": "SMITAI Backend Ready",
                "tools": TOOLS,
                "endpoint": f"http://{BACKEND_HOST}:{BACKEND_PORT}",
            })
        else:
            respond_json(self, 404, {"error": "Not found"})

    def do_POST(self):
        path = urlparse(self.path).path
        if path != "/execute_tool":
            respond_json(self, 404, {"error": "Not found"})
            return

        try:
            length = int(self.headers.get("Content-Length", "0"))
            payload = self.rfile.read(length).decode("utf-8") if length else "{}"
            data = json.loads(payload or "{}")
        except Exception as e:
            respond_json(self, 400, {"success": False, "error": f"Bad JSON: {e}"})
            return

        result = asyncio.run(self.execute_tool_async(data))
        respond_json(self, 200, result)

    async def execute_tool_async(self, data: dict):
        tool = data.get("tool")
        params = data.get("params", {}) or {}

        ctx = p.ToolContext(
            session_id="demo_session",
            agent_id="demo_agent",
            customer_id="demo_customer"
        )

        try:
            if tool == "fetch_billing_by_phone":
                return as_ok(tool, await fetch_billing_by_phone(ctx, params.get("phone", "+79123456789")))
            if tool == "check_outage_gas":
                return as_ok(tool, await check_outage_gas(ctx, params.get("address", "Москва, ул. Ленина 10")))
            if tool == "check_address_gas":
                return as_ok(tool, await check_address_gas(ctx, params.get("address", "Москва, ул. Ленина 10")))
            if tool == "get_tariffs_gas":
                return as_ok(tool, await get_tariffs_gas(ctx, params.get("active", True)))
            if tool == "promise_payment":
                return as_ok(tool, await promise_payment(ctx, params.get("contract_number", "12345678"), params.get("amount", 150.0)))
            if tool == "ping_router":
                return as_ok(tool, await ping_router(ctx, params.get("contract_number", "12345678")))
            if tool == "create_lead_amocrm":
                return as_ok(tool, await create_lead_amocrm(ctx, params.get("pipeline", "b2c"),
                                                            params.get("contact", {"name": "Тест", "phone": "+79123456789"}),
                                                            params.get("lead", {"name": "Тестовый лид"})))
            return {"success": False, "error": f"Unknown tool: {tool}"}
        except Exception as e:
            return {"success": False, "error": f"Tool execution error: {e}", "tool": tool, "params": params}

def as_ok(tool: str, result):
    if hasattr(result, "data"):
        return {"success": True, "tool": tool, "data": result.data, "raw_result": str(result)}
    return {"success": True, "tool": tool, "result": str(result)}

def run_server():
    print("[backend] Запуск SMITAI Backend сервера...")
    print(f"[backend] Сервер: http://{BACKEND_HOST}:{BACKEND_PORT}")
    print("[backend] GET  /healthz, /status, /tools")
    print("[backend] POST /execute_tool")

    httpd = HTTPServer((BACKEND_HOST, BACKEND_PORT), SMITAIHandler)
    try:
        print("[backend] Сервер запущен. Ctrl+C — остановка.")
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\n[backend] Сервер остановлен.")
    finally:
        httpd.server_close()

if __name__ == "__main__":
    run_server()
