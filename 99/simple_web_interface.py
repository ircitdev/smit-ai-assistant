"""
Простой веб-интерфейс для SMIT AI Assistant
"""
import os
import asyncio
from pathlib import Path
from fastapi import FastAPI, Request, Form, Response
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
import uvicorn

# HTML шаблон интерфейса
HTML_TEMPLATE = '''
<!DOCTYPE html>
<html lang="ru">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>SMIT AI Assistant</title>
    <style>
        body {
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
            max-width: 800px;
            margin: 0 auto;
            padding: 20px;
            background: #f5f5f5;
        }
        .container {
            background: white;
            border-radius: 10px;
            padding: 30px;
            box-shadow: 0 2px 10px rgba(0,0,0,0.1);
        }
        .header {
            text-align: center;
            margin-bottom: 30px;
            color: #2c3e50;
        }
        .status {
            background: #e8f5e8;
            border: 1px solid #4caf50;
            padding: 15px;
            border-radius: 5px;
            margin-bottom: 20px;
        }
        .status.error {
            background: #ffeaea;
            border-color: #f44336;
        }
        .chat-container {
            border: 1px solid #ddd;
            border-radius: 5px;
            height: 400px;
            overflow-y: auto;
            padding: 15px;
            background: #fafafa;
            margin-bottom: 20px;
        }
        .message {
            margin-bottom: 15px;
            padding: 10px;
            border-radius: 5px;
        }
        .message.user {
            background: #e3f2fd;
            text-align: right;
        }
        .message.assistant {
            background: #f1f8e9;
        }
        .input-group {
            display: flex;
            gap: 10px;
        }
        input[type="text"] {
            flex: 1;
            padding: 10px;
            border: 1px solid #ddd;
            border-radius: 5px;
            font-size: 16px;
        }
        button {
            padding: 10px 20px;
            background: #2196f3;
            color: white;
            border: none;
            border-radius: 5px;
            cursor: pointer;
            font-size: 16px;
        }
        button:hover {
            background: #1976d2;
        }
        .examples {
            margin-top: 20px;
            padding: 15px;
            background: #f8f9fa;
            border-radius: 5px;
        }
        .examples h4 {
            margin-top: 0;
            color: #495057;
        }
        .example-btn {
            display: inline-block;
            margin: 5px;
            padding: 5px 10px;
            background: #6c757d;
            color: white;
            text-decoration: none;
            border-radius: 3px;
            font-size: 12px;
        }
        .example-btn:hover {
            background: #545b62;
        }
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>🤖 SMIT AI Assistant</h1>
            <p>Интеллектуальный помощник интернет-провайдера СМИТ</p>
        </div>

        <div class="status">
            ✅ <strong>Статус:</strong> Ассистент запущен и готов к работе<br>
            🔧 <strong>Версия:</strong> Simple Version (Demo)<br>
            ⚙️ <strong>Режим:</strong> Embedded Parlant Server
        </div>

        <div id="chat-container" class="chat-container">
            <div class="message assistant">
                <strong>СМИТ Ассистент:</strong> Здравствуйте! Я AI-помощник интернет-провайдера СМИТ. 
                Для проверки договора введите ваш номер телефона в формате +79XXXXXXXXX
            </div>
        </div>

        <form method="post" action="/chat" class="input-group">
            <input type="text" name="message" placeholder="Введите сообщение..." required>
            <button type="submit">Отправить</button>
        </form>

        <div class="examples">
            <h4>Примеры запросов:</h4>
            <a href="/chat?message=+79123456789" class="example-btn">+79123456789</a>
            <a href="/chat?message=8(912)345-67-89" class="example-btn">8(912)345-67-89</a>
            <a href="/chat?message=Режим работы" class="example-btn">Режим работы</a>
            <a href="/chat?message=Привет" class="example-btn">Привет</a>
        </div>

        <div style="margin-top: 30px; text-align: center; color: #666; font-size: 12px;">
            <p>SMIT AI Assistant • Версия: Simple Demo • Parlant SDK v3.0.2</p>
        </div>
    </div>

    <script>
        // Автоскролл чата вниз
        const chatContainer = document.getElementById('chat-container');
        chatContainer.scrollTop = chatContainer.scrollHeight;
    </script>
</body>
</html>
'''

app = FastAPI(title="SMIT AI Assistant Web Interface")

@app.get("/", response_class=HTMLResponse)
async def home():
    return HTML_TEMPLATE

@app.post("/chat", response_class=HTMLResponse)
async def chat(message: str = Form(...)):
    # Простая логика обработки сообщений для демонстрации
    response = process_message(message)
    
    # Обновляем HTML с новыми сообщениями
    chat_html = HTML_TEMPLATE.replace(
        '<div class="message assistant">',
        f'<div class="message user"><strong>Вы:</strong> {message}</div>'
        f'<div class="message assistant"><strong>СМИТ Ассистент:</strong> {response}</div>'
        f'<div class="message assistant" style="display:none;">'
    )
    
    return chat_html

@app.get("/chat", response_class=HTMLResponse) 
async def chat_get(message: str):
    return await chat(message)

def process_message(message: str) -> str:
    """Простая обработка сообщений для демо"""
    message_lower = message.lower()
    
    # Проверка телефона
    import re
    phone_clean = re.sub(r'\D', '', message)
    if phone_clean.startswith('79') and len(phone_clean) == 11:
        return f"✅ Номер телефона {message} корректен и нормализован как +{phone_clean}. В полной версии здесь будет проверка в биллинге."
    elif phone_clean.startswith('8') and len(phone_clean) == 11:
        normalized = f"+7{phone_clean[1:]}"
        return f"✅ Номер телефона нормализован с {message} на {normalized}. В полной версии здесь будет проверка в биллинге."
    
    # Режим работы
    if any(word in message_lower for word in ['режим', 'работ', 'час', 'время']):
        return "🕒 Режим работы СМИТ: Ежедневно 08:00–21:45, техподдержка 24/7. Тел.: +7 (8442) 61-00-00"
    
    # Приветствие
    if any(word in message_lower for word in ['привет', 'hello', 'здравствуй', 'добро']):
        return "👋 Здравствуйте! Я AI-ассистент СМИТ. Для проверки договора введите номер телефона в формате +79XXXXXXXXX"
    
    # По умолчанию
    return f"Получил сообщение: '{message}'. В полной версии здесь будет полноценная обработка через Parlant SDK с различными сценариями (новый клиент, поддержка, долги)."

if __name__ == "__main__":
    print("[WEB] Запуск веб-интерфейса SMIT AI Assistant...")
    print("[INFO] Интерфейс будет доступен по адресу: http://127.0.0.1:3000")
    print("[INFO] Для остановки нажмите Ctrl+C")
    
    uvicorn.run(
        app, 
        host="127.0.0.1", 
        port=3000, 
        log_level="info",
        access_log=False
    )