#!/usr/bin/env python3
"""
Скрипт для запуска полного Parlant сервера с веб-интерфейсом
"""

import asyncio
import os
from dotenv import load_dotenv

# Загружаем переменные окружения
load_dotenv(".env")

# Проверяем что PARLANT_ENV=development
os.environ["PARLANT_ENV"] = "development"

# Импортируем Parlant server модули
from parlant.bin.server import start_parlant

async def main():
    """Запуск полного Parlant сервера с веб-интерфейсом"""
    print("Запуск полного Parlant сервера с веб-интерфейсом...")
    
    # Параметры сервера
    class ServerParams:
        def __init__(self):
            self.port = 8800
            self.tool_service_port = 8820
            self.log_level = "INFO"
            self.migrate = False
            self.modules = []
            self.session_store = "local"
            self.customer_store = "local"
            self.config_file = None
            self.configure_hooks = None
            self.configure_container = None
            self.initialize_container = None
    
    params = ServerParams()
    
    # Запускаем сервер через официальный API
    await start_parlant(params)

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\nСервер остановлен пользователем")
    except Exception as e:
        print(f"Ошибка запуска сервера: {e}")
        import traceback
        traceback.print_exc()