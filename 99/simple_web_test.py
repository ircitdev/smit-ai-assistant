#!/usr/bin/env python3
"""
Простой рабочий веб-интерфейс для тестирования SMIT AI Assistant
"""

import asyncio
import os
import sys
from pathlib import Path
from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
import uvicorn
from dotenv import load_dotenv

# Load environment
load_dotenv(".env")

# Set Parlant environment
os.environ.setdefault("PARLANT_MODE", "embedded")
os.environ.setdefault("PARLANT_TOOLS_HOST", "127.0.0.1")
os.environ.setdefault("PARLANT_TOOLS_PORT", "8830")  # Unique port
os.environ.setdefault("PARLANT_BASE_URL", "http://127.0.0.1:8800")

import parlant.sdk as p

# Use tools_simple (fixed version)
try:
    from tools_simple import (
        fetch_billing_by_phone,
        check_address_gas,
        get_tariffs_gas,
        get_addons_gas,
        create_lead_amocrm,
        append_lead_gas,
        extract_zone_from_address,
        parse_slot_ru,
        promise_payment,
        schedule_callback,
        create_freescout_ticket,
        ping_router
    )
except ImportError as e:
    print(f"[ERROR] Cannot import tools: {e}")
    sys.exit(1)

# FastAPI app
app = FastAPI(title="SMIT AI Assistant - Simple Test Interface")

# Global vars
parlant_server = None
agent = None

HTML_PAGE = """
<!DOCTYPE html>
<html>
<head>
    <title>SMIT AI Assistant - Test</title>
    <meta charset="utf-8">
    <style>
        body { font-family: Arial, sans-serif; max-width: 800px; margin: 0 auto; padding: 20px; }
        .chat-container { border: 1px solid #ddd; height: 400px; padding: 10px; overflow-y: scroll; margin-bottom: 10px; }
        .message { margin-bottom: 10px; }
        .user { text-align: right; color: blue; }
        .assistant { text-align: left; color: green; }
        .input-area { display: flex; }
        .input-area input { flex: 1; padding: 10px; margin-right: 10px; }
        .input-area button { padding: 10px 20px; }
    </style>
</head>
<body>
    <h1>🎯 SMIT AI Assistant - Тест с исправленной архитектурой</h1>
    <div id="chat" class="chat-container"></div>
    <div class="input-area">
        <input type="text" id="messageInput" placeholder="Введите номер телефона (+79XXXXXXXXX) или сообщение...">
        <button onclick="sendMessage()">Отправить</button>
    </div>

    <script>
        let sessionId = null;

        async function sendMessage() {
            const input = document.getElementById('messageInput');
            const message = input.value.trim();
            if (!message) return;

            // Add user message to chat
            addMessage(message, 'user');
            input.value = '';

            try {
                const response = await fetch('/chat', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ 
                        message: message,
                        session_id: sessionId 
                    })
                });

                const data = await response.json();
                
                if (data.session_id) {
                    sessionId = data.session_id;
                }
                
                // Add assistant response
                addMessage(data.response, 'assistant');
                
            } catch (error) {
                addMessage('Ошибка: ' + error.message, 'assistant');
            }
        }

        function addMessage(text, sender) {
            const chat = document.getElementById('chat');
            const div = document.createElement('div');
            div.className = `message ${sender}`;
            div.innerHTML = `<strong>${sender === 'user' ? 'Вы' : 'СМИТ Ассистент'}:</strong> ${text}`;
            chat.appendChild(div);
            chat.scrollTop = chat.scrollHeight;
        }

        // Send message on Enter
        document.getElementById('messageInput').addEventListener('keypress', function(e) {
            if (e.key === 'Enter') {
                sendMessage();
            }
        });

        // Initial greeting
        addMessage('Добро пожаловать! Введите номер телефона для проверки договора.', 'assistant');
    </script>
</body>
</html>
"""

@app.get("/", response_class=HTMLResponse)
async def home():
    return HTML_PAGE

@app.post("/chat")
async def chat_endpoint(request: Request):
    try:
        data = await request.json()
        message = data.get("message", "")
        session_id = data.get("session_id")
        
        # Create session if needed
        if not session_id and agent:
            session = await agent.create_session()
            session_id = session.id
        
        if not agent:
            return JSONResponse({
                "response": "⚠️ Агент не готов. Попробуйте перезагрузить страницу через минуту.",
                "session_id": session_id
            })
        
        # Send message to agent
        session = await agent.get_session(session_id) if session_id else await agent.create_session()
        response = await session.send(message)
        
        return JSONResponse({
            "response": response.text,
            "session_id": session.id
        })
        
    except Exception as e:
        return JSONResponse({
            "response": f"❌ Ошибка: {str(e)}",
            "session_id": session_id
        })

async def create_agent():
    global parlant_server, agent
    
    try:
        print("[INIT] Создаю Parlant сервер...")
        parlant_server = p.Server()
        await parlant_server.__aenter__()
        print("[OK] Parlant сервер запущен")
        
        print("[INIT] Создаю агента SMITAI-TEST...")
        agent = await parlant_server.create_agent(
            name="SMITAI-TEST",
            description="СМИТ AI Assistant - Тестовая версия с исправленной архитектурой"
        )
        print(f"[OK] Агент создан: {agent.id}")
        
        # Add simple guidelines
        print("[INIT] Добавляю базовые сценарии...")
        
        # Basic greeting and phone request
        await agent.create_guideline(
            condition="Старт диалога или приветствие",
            action="Поприветствуй и попроси номер телефона для проверки договора в формате +79XXXXXXXXX"
        )
        
        # Phone number processing
        await agent.create_guideline(
            condition="Клиент ввёл номер телефона",
            action="Проверь договор по номеру через fetch_billing_by_phone(phone)",
            tools=[fetch_billing_by_phone]
        )
        
        # Not found - new client
        await agent.create_guideline(
            condition="Номер не найден в биллинге (found == false)",
            action="Сообщи что номер не найден в биллинге и предложи оформить новое подключение"
        )
        
        # Found - show info
        await agent.create_guideline(
            condition="Договор найден (found == true)",
            action="Покажи информацию: ФИО, договор, адрес, тариф, баланс. Если баланс отрицательный - предложи пополнение."
        )
        
        print("[OK] Сценарии добавлены")
        return True
        
    except Exception as e:
        print(f"[ERROR] Ошибка создания агента: {e}")
        import traceback
        traceback.print_exc()
        return False

@app.on_event("startup")
async def startup():
    success = await create_agent()
    if success:
        print("\n" + "="*50)
        print("🎯 SMIT AI Assistant - Test Interface Ready!")
        print("="*50)
        print("📱 Откройте: http://127.0.0.1:3999")
        print("🧪 Протестируйте исправленную архитектуру")
        print("="*50)

@app.on_event("shutdown")
async def shutdown():
    global parlant_server
    if parlant_server:
        await parlant_server.__aexit__(None, None, None)

if __name__ == "__main__":
    print("[INIT] Запускаю простой тестовый интерфейс...")
    uvicorn.run(
        app,
        host="127.0.0.1",
        port=3999,  # Unique port
        log_level="error"  # Reduce logging noise
    )