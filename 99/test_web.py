#!/usr/bin/env python3
# Тестовый скрипт для запуска Parlant с веб-интерфейсом

import asyncio
import os
from dotenv import load_dotenv
load_dotenv(".env")

import parlant.sdk as p

async def main():
    print("Запуск Parlant сервера с веб-интерфейсом...")
    
    # Пробуем с модулем chat
    modules = []
    try:
        modules = ["chat"]  # попробуем включить чат-модуль
    except:
        pass
        
    async with p.Server(port=8800, modules=modules) as server:
        print(f"Parlant сервер запущен на http://localhost:8800")
        print("Ожидание подключений...")
        
        # Создадим простого агента для тестирования
        agent = await server.create_agent(
            name="TestAgent",
            description="Test agent for web interface"
        )
        print(f"Агент создан: {agent.id}")
        
        # Держим сервер живым
        await asyncio.sleep(3600)

if __name__ == "__main__":
    asyncio.run(main())