"""
Интегрированная версия SMIT AI Assistant с веб-интерфейсом
"""
import os
import asyncio
import httpx
import json
from datetime import datetime
from fastapi import FastAPI, Request, Form
from fastapi.responses import HTMLResponse
import uvicorn
from dotenv import load_dotenv

# Load environment variables
load_dotenv(".env")

# Set Parlant environment with different ports to avoid conflicts
os.environ.setdefault("PARLANT_MODE", (os.getenv("PARLANT_MODE") or "embedded").strip().lower())
os.environ.setdefault("PARLANT_BASE_URL", os.getenv("PARLANT_BASE_URL") or "http://127.0.0.1:8801")
os.environ.setdefault("PARLANT_TOOLS_HOST", "127.0.0.1")
os.environ.setdefault("PARLANT_TOOLS_PORT", "8821")
os.environ.setdefault("PARLANT_TOOLS_PUBLIC_URL", "http://127.0.0.1:8821")

print("[INIT] SMIT AI Assistant (Integrated Version)")
print(f"[INIT] Mode: {os.getenv('PARLANT_MODE')}")

# Global variables for Parlant components
parlant_agent = None
parlant_server = None

# HTML шаблон интерфейса
HTML_TEMPLATE = '''
<!DOCTYPE html>
<html lang="ru">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>SMIT AI Assistant</title>
    <style>
        body {{
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
            max-width: 900px;
            margin: 0 auto;
            padding: 20px;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            min-height: 100vh;
        }}
        .container {{
            background: white;
            border-radius: 15px;
            padding: 30px;
            box-shadow: 0 10px 30px rgba(0,0,0,0.2);
        }}
        .header {{
            text-align: center;
            margin-bottom: 30px;
            color: #2c3e50;
        }}
        .header h1 {{
            margin: 0;
            color: #764ba2;
        }}
        .status {{
            background: linear-gradient(45deg, #4CAF50, #45a049);
            color: white;
            padding: 15px;
            border-radius: 10px;
            margin-bottom: 20px;
            text-align: center;
        }}
        .chat-container {{
            border: 2px solid #e0e0e0;
            border-radius: 10px;
            height: 400px;
            overflow-y: auto;
            padding: 15px;
            background: #fafafa;
            margin-bottom: 20px;
        }}
        .message {{
            margin-bottom: 15px;
            padding: 12px;
            border-radius: 10px;
            animation: fadeIn 0.3s ease-in;
        }}
        .message.user {{
            background: linear-gradient(45deg, #2196F3, #21CBF3);
            color: white;
            text-align: right;
            margin-left: 50px;
        }}
        .message.assistant {{
            background: linear-gradient(45deg, #4CAF50, #45a049);
            color: white;
            margin-right: 50px;
        }}
        .input-group {{
            display: flex;
            gap: 10px;
            margin-bottom: 20px;
        }}
        input[type="text"] {{
            flex: 1;
            padding: 15px;
            border: 2px solid #ddd;
            border-radius: 25px;
            font-size: 16px;
            outline: none;
            transition: border-color 0.3s;
        }}
        input[type="text"]:focus {{
            border-color: #764ba2;
        }}
        button {{
            padding: 15px 30px;
            background: linear-gradient(45deg, #667eea, #764ba2);
            color: white;
            border: none;
            border-radius: 25px;
            cursor: pointer;
            font-size: 16px;
            transition: transform 0.2s;
        }}
        button:hover {{
            transform: translateY(-2px);
        }}
        .examples {{
            margin-top: 20px;
            padding: 20px;
            background: #f8f9fa;
            border-radius: 10px;
        }}
        .examples h4 {{
            margin-top: 0;
            color: #495057;
        }}
        .example-btn {{
            display: inline-block;
            margin: 5px;
            padding: 8px 15px;
            background: linear-gradient(45deg, #6c757d, #5a6268);
            color: white;
            text-decoration: none;
            border-radius: 20px;
            font-size: 12px;
            transition: transform 0.2s;
        }}
        .example-btn:hover {{
            transform: translateY(-1px);
        }}
        @keyframes fadeIn {{
            from {{ opacity: 0; transform: translateY(10px); }}
            to {{ opacity: 1; transform: translateY(0); }}
        }}
        .footer {{
            margin-top: 30px;
            text-align: center;
            color: #666;
            font-size: 12px;
        }}
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>🤖 SMIT AI Assistant</h1>
            <p>Интеллектуальный помощник интернет-провайдера СМИТ</p>
        </div>

        <div class="status">
            ✅ <strong>Статус:</strong> {status_message}
        </div>

        <div id="chat-container" class="chat-container">
            {chat_history}
        </div>

        <form method="post" action="/chat" class="input-group">
            <input type="text" name="message" placeholder="Введите сообщение..." required autofocus>
            <button type="submit">Отправить</button>
        </form>

        <div class="examples">
            <h4>Примеры запросов:</h4>
            <a href="/chat?message=+79123456789" class="example-btn">+79123456789</a>
            <a href="/chat?message=8(912)345-67-89" class="example-btn">8(912)345-67-89</a>
            <a href="/chat?message=Режим работы" class="example-btn">Режим работы</a>
            <a href="/chat?message=Привет" class="example-btn">Привет</a>
            <a href="/chat?message=Помощь" class="example-btn">Помощь</a>
        </div>

        <div class="footer">
            <p>SMIT AI Assistant • Integrated Version • Parlant SDK v3.0.2</p>
            <p>Время работы сессии: {uptime}</p>
        </div>
    </div>

    <script>
        const chatContainer = document.getElementById('chat-container');
        chatContainer.scrollTop = chatContainer.scrollHeight;
        
        // Auto-focus на поле ввода
        document.querySelector('input[name="message"]').focus();
    </script>
</body>
</html>
'''

# Хранилище сообщений чата
chat_messages = []
start_time = datetime.now()

app = FastAPI(title="SMIT AI Assistant - Integrated")

@app.get("/", response_class=HTMLResponse)
async def home():
    return render_chat_page()

@app.post("/chat", response_class=HTMLResponse)
async def chat_post(message: str = Form(...)):
    response = await process_message_with_parlant(message)
    
    # Добавляем сообщения в историю
    chat_messages.append({"type": "user", "content": message, "timestamp": datetime.now()})
    chat_messages.append({"type": "assistant", "content": response, "timestamp": datetime.now()})
    
    # Ограничиваем историю последними 20 сообщениями
    if len(chat_messages) > 20:
        chat_messages[:] = chat_messages[-20:]
    
    return render_chat_page()

@app.get("/chat", response_class=HTMLResponse) 
async def chat_get(message: str):
    return await chat_post(message)

def render_chat_page():
    """Отрендерить страницу чата с историей"""
    global parlant_agent, start_time
    
    # Генерируем HTML для истории чата
    chat_html = ""
    if not chat_messages:
        chat_html = '''
        <div class="message assistant">
            <strong>СМИТ Ассистент:</strong> Здравствуйте! Я AI-помощник интернет-провайдера СМИТ. 
            Для проверки договора введите ваш номер телефона в формате +79XXXXXXXXX
        </div>
        '''
    else:
        for msg in chat_messages:
            msg_class = "user" if msg["type"] == "user" else "assistant"
            sender = "Вы" if msg["type"] == "user" else "СМИТ Ассистент"
            timestamp = msg["timestamp"].strftime("%H:%M")
            chat_html += f'''
            <div class="message {msg_class}">
                <strong>{sender}:</strong> {msg["content"]}
                <div style="font-size: 10px; opacity: 0.7; margin-top: 5px;">{timestamp}</div>
            </div>
            '''
    
    # Статус системы
    agent_status = "Агент подключен" if parlant_agent else "Подключение к агенту..."
    uptime = str(datetime.now() - start_time).split('.')[0]
    
    return HTML_TEMPLATE.format(
        chat_history=chat_html,
        status_message=agent_status,
        uptime=uptime
    )

async def check_phone_billing(phone: str) -> dict:
    """Проверка номера телефона через биллинг API СМИТ"""
    try:
        # Нормализуем номер для API
        clean_phone = phone.replace('+', '').replace('-', '').replace('(', '').replace(')', '').replace(' ', '')
        if clean_phone.startswith('8'):
            clean_phone = '7' + clean_phone[1:]
        elif clean_phone.startswith('79'):
            pass  # already normalized
        else:
            return {"error": "Неверный формат номера"}
        
        # Запрос к биллингу СМИТ
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.post(
                f"http://bill.smit34.ru/static/cassa_pay/phone.php?phone={clean_phone}"
            )
            
            if response.status_code == 200:
                try:
                    data = response.json()
                    return {
                        "success": True,
                        "phone": clean_phone,
                        "billing_data": data
                    }
                except json.JSONDecodeError:
                    # Если не JSON, возвращаем текст
                    return {
                        "success": True, 
                        "phone": clean_phone,
                        "billing_data": {"raw_response": response.text}
                    }
            else:
                return {
                    "error": f"Ошибка запроса к биллингу: {response.status_code}",
                    "phone": clean_phone
                }
                
    except Exception as e:
        return {"error": f"Ошибка соединения с биллингом: {str(e)}"}

async def process_message_with_parlant(message: str) -> str:
    """Обработка сообщения через Parlant агента с реальным биллингом"""
    global parlant_agent, parlant_server
    
    if not parlant_agent:
        return "⚠️ Агент еще не готов. Попробуйте через несколько секунд."
    
    try:
        # Проверяем, является ли сообщение номером телефона
        import re
        phone_clean = re.sub(r'\D', '', message)
        if (phone_clean.startswith('79') and len(phone_clean) == 11) or (phone_clean.startswith('8') and len(phone_clean) == 11):
            # Проверяем через биллинг API
            billing_result = await check_phone_billing(message)
            return handle_billing_response(message, billing_result)
        
        # Если не номер телефона, используем упрощенную логику
        return process_message_simple(message)
        
    except Exception as e:
        return f"❌ Ошибка обработки: {str(e)}"

def handle_billing_response(original_phone: str, billing_result: dict) -> str:
    """Обработка ответа биллинга и определение сценария"""
    
    if "error" in billing_result:
        return f"❌ {billing_result['error']}<br><br>Попробуйте еще раз или обратитесь в техподдержку: +7 (8442) 61-00-00"
    
    if not billing_result.get("success"):
        return "❌ Не удалось проверить номер в биллинге. Попробуйте позже."
    
    phone = billing_result.get("phone", original_phone)
    billing_data = billing_result.get("billing_data", {})
    
    # Логирование для отладки (можно удалить в продакшене)
    print(f"[BILLING] Phone: {phone}, Data: {billing_data}")
    
    # Анализируем ответ биллинга СМИТ (структура: {"client": {...}})
    if isinstance(billing_data, dict) and "client" in billing_data:
        client = billing_data["client"]
        
        # Извлекаем данные клиента с проверкой на None
        fullname = (client.get("fullname") or "").strip()
        contract_number = (client.get("contract_number") or "").strip()
        address = (client.get("address") or "").strip()
        tariff = (client.get("tariff") or "").strip()
        balance_str = client.get("ballance") or "0"  # typo in API: "ballance" instead of "balance"
        
        # Конвертируем баланс в число
        try:
            balance = float(balance_str)
        except (ValueError, TypeError):
            balance = 0
        
        # Сценарий 1: Клиент с задолженностью
        if balance < 0:
            return f"""💰 <strong>Клиент найден:</strong> {fullname}<br>
            📋 <strong>Договор:</strong> №{contract_number}<br>
            📍 <strong>Адрес:</strong> {address}<br>
            📦 <strong>Тариф:</strong> {tariff}<br>
            ⚠️ <strong>Баланс:</strong> {balance:.2f} руб. (задолженность)<br><br>
            
            Для восстановления услуг необходимо пополнить баланс:<br>
            • Через сайт smit34.ru<br>
            • В офисах СМИТ<br>
            • Банковской картой<br><br>
            
            После пополнения услуги восстановятся автоматически в течение 5-10 минут."""
        
        # Сценарий 2: Активный клиент с положительным балансом
        else:
            return f"""✅ <strong>Добро пожаловать, {fullname}!</strong><br>
            📋 <strong>Договор:</strong> №{contract_number}<br>
            📍 <strong>Адрес:</strong> {address}<br>
            📦 <strong>Тариф:</strong> {tariff}<br>
            💰 <strong>Баланс:</strong> {balance:.2f} руб.<br><br>
            
            Чем могу помочь?<br>
            • Информация о тарифах и услугах<br>
            • Техническая поддержка<br>
            • Пополнение баланса<br>
            • Смена тарифного плана"""
    
    # Сценарий 3: Если структура ответа не содержит client или другой формат
    elif isinstance(billing_data, dict):
        # Проверяем другие возможные поля для определения статуса
        if billing_data.get("found") == False or billing_data.get("status") == "not_found":
            return f"""🆕 <strong>Добро пожаловать в СМИТ!</strong><br>
            📞 <strong>Телефон:</strong> +{phone}<br><br>
            
            Данный номер не найден в нашей базе клиентов.<br>
            Хотите подключиться к интернету от СМИТ?<br><br>
            
            <strong>Популярные тарифы:</strong><br>
            • Быстрый старт 100 - 650₽ (100 Мбит/с)<br>
            • Комфорт 300 - 990₽ (300 Мбит/с)<br>
            • Максимум 500 - 1390₽ (500 Мбит/с)<br><br>
            
            Для подключения укажите ваш адрес."""
        else:
            # Сценарий по умолчанию - неопределенный статус
            return f"""📋 <strong>Номер найден в системе</strong><br>
            📞 <strong>Телефон:</strong> +{phone}<br><br>
            
            Данные: {str(billing_data)[:200]}{"..." if len(str(billing_data)) > 200 else ""}<br><br>
            
            Для получения подробной информации обратитесь в службу поддержки:<br>
            📞 +7 (8442) 61-00-00<br>
            ⏰ Круглосуточно"""
    
    else:
        # Если ответ не в ожидаемом формате
        raw_response = billing_data.get("raw_response", str(billing_data))
        return f"""📋 <strong>Ответ получен от биллинга</strong><br>
        📞 <strong>Телефон:</strong> +{phone}<br><br>
        
        Данные: {raw_response[:200]}{"..." if len(str(raw_response)) > 200 else ""}<br><br>
        
        Для расшифровки обратитесь в поддержку: +7 (8442) 61-00-00"""

def process_message_simple(message: str) -> str:
    """Упрощенная обработка сообщений"""
    message_lower = message.lower()
    
    # Проверка телефона
    import re
    phone_clean = re.sub(r'\D', '', message)
    if phone_clean.startswith('79') and len(phone_clean) == 11:
        return f"✅ Номер телефона {message} корректен и нормализован как +{phone_clean}. В полной версии здесь будет проверка в биллинге и определение сценария."
    elif phone_clean.startswith('8') and len(phone_clean) == 11:
        normalized = f"+7{phone_clean[1:]}"
        return f"✅ Номер телефона нормализован с {message} на {normalized}. В полной версии здесь будет проверка в биллинге и определение дальнейших действий."
    
    # Режим работы
    if any(word in message_lower for word in ['режим', 'работ', 'час', 'время', 'график']):
        return "🕒 <strong>Режим работы СМИТ:</strong><br>• Ежедневно 08:00–21:45<br>• Техподдержка 24/7<br>• Телефон: +7 (8442) 61-00-00"
    
    # Приветствие
    if any(word in message_lower for word in ['привет', 'hello', 'здравствуй', 'добро', 'hi']):
        return "👋 Добро пожаловать в СМИТ! Я ваш AI-ассистент. Могу помочь с:<br>• Проверкой договора по номеру телефона<br>• Информацией о тарифах и услугах<br>• Техническими вопросами<br><br>Введите ваш номер телефона для начала работы."
    
    # Помощь
    if any(word in message_lower for word in ['помощь', 'help', 'что', 'как', 'можешь']):
        return """🔧 <strong>Доступные команды:</strong><br>
        • Введите номер телефона (+79XXXXXXXXX) - для проверки договора<br>
        • "Режим работы" - узнать часы работы<br>
        • "Тарифы" - информация о тарифных планах<br>
        • "Техподдержка" - получить контакты поддержки<br><br>
        📞 В полной версии доступны полные сценарии обработки клиентов."""
    
    # Тарифы
    if any(word in message_lower for word in ['тариф', 'план', 'стоимость', 'цена']):
        return """💰 <strong>Популярные тарифы СМИТ:</strong><br>
        • Быстрый старт 100 - 650₽ (100 Мбит/с)<br>
        • Комфорт 300 - 990₽ (300 Мбит/с)<br>  
        • Максимум 500 - 1390₽ (500 Мбит/с)<br><br>
        📱 Для подключения введите ваш номер телефона."""
    
    # Техподдержка
    if any(word in message_lower for word in ['техподдержка', 'поддержка', 'проблема', 'не работает']):
        return """🛠️ <strong>Техническая поддержка СМИТ:</strong><br>
        • Телефон: +7 (8442) 61-00-00<br>
        • Работает: 24/7<br>
        • Email: support@smit34.ru<br><br>
        📞 Для диагностики введите номер вашего договора."""
    
    # По умолчанию
    return f"""📝 Получил сообщение: "<em>{message}</em>"<br><br>
    ⚡ В полной версии здесь будет обработка через Parlant SDK с полными сценариями:<br>
    • Новый клиент - проверка покрытия и оформление<br>
    • Существующий клиент - поддержка и услуги<br>  
    • Работа с задолженностями<br>
    • Интеграция с биллингом и CRM<br><br>
    💡 Попробуйте ввести номер телефона или одну из команд выше."""

async def init_parlant_agent():
    """Инициализация Parlant агента"""
    global parlant_agent, parlant_server
    
    try:
        print("[PARLANT] Инициализация Parlant SDK...")
        import parlant.sdk as p
        
        # Создаем embedded сервер
        parlant_server = p.Server()
        await parlant_server.__aenter__()
        print("[PARLANT] Embedded сервер запущен")
        
        # Создаем агента
        try:
            # Пытаемся найти существующего агента
            agents = await parlant_server.list_agents()
            for agent in agents or []:
                if getattr(agent, "name", "") == "SMITAI-INTEGRATED":
                    parlant_agent = agent
                    print("[PARLANT] Найден существующий агент")
                    break
        except:
            pass
            
        if not parlant_agent:
            parlant_agent = await parlant_server.create_agent(
                name="SMITAI-INTEGRATED", 
                description="SMIT AI Assistant - Integrated Version"
            )
            print("[PARLANT] Создан новый агент")
        
        print(f"[PARLANT] Агент готов: {parlant_agent.name}")
        return True
        
    except Exception as e:
        print(f"[ERROR] Ошибка инициализации Parlant: {e}")
        return False

@app.on_event("startup")
async def startup_event():
    """Инициализация при запуске FastAPI"""
    print("[STARTUP] Инициализация интегрированного ассистента...")
    await init_parlant_agent()
    print("[STARTUP] Готов к работе!")

@app.on_event("shutdown")  
async def shutdown_event():
    """Очистка при завершении"""
    global parlant_server
    if parlant_server:
        try:
            await parlant_server.__aexit__(None, None, None)
        except:
            pass

if __name__ == "__main__":
    print("[WEB] Запуск интегрированного SMIT AI Assistant...")
    print("[INFO] Интерфейс будет доступен по адресу: http://127.0.0.1:3001")
    print("[INFO] Для остановки нажмите Ctrl+C")
    
    uvicorn.run(
        app, 
        host="127.0.0.1",
        port=3001, 
        log_level="info"
    )