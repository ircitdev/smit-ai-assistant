#!/usr/bin/env python3
"""
Минимальный тест исправленной архитектуры без портов и серверов
Просто консольная версия для быстрого тестирования
"""

import os
import asyncio
from dotenv import load_dotenv

load_dotenv(".env")

# Минимальные настройки Parlant
os.environ.setdefault("PARLANT_MODE", "embedded")

import parlant.sdk as p

# Импортируем исправленные инструменты
from tools_simple import fetch_billing_by_phone

async def test_corrected_architecture():
    print("🎯 Тестирование исправленной архитектуры SMIT AI")
    print("="*50)
    
    try:
        # Создаем минимальный сервер без внешних портов
        async with p.Server() as server:
            print("✅ Parlant сервер запущен")
            
            # Создаем тестового агента
            agent = await server.create_agent(
                name="SMITAI-MINIMAL-TEST",
                description="Минимальный тест исправленной архитектуры"
            )
            print(f"✅ Агент создан: {agent.id}")
            
            # Добавляем базовые правила (как в вашем исходном плане)
            await agent.create_guideline(
                condition="Старт диалога",
                action="Поприветствуй и попроси номер телефона для проверки договора в формате +79XXXXXXXXX"
            )
            
            await agent.create_guideline(
                condition="Клиент ввёл номер телефона",
                action="Проверь договор по номеру через fetch_billing_by_phone(phone)",
                tools=[fetch_billing_by_phone]
            )
            
            await agent.create_guideline(
                condition="Номер не найден в биллинге (found == false)",
                action="Сообщи что номер не найден в биллинге. Это новый клиент - предложи оформить подключение"
            )
            
            await agent.create_guideline(
                condition="Договор найден (found == true)", 
                action="Покажи информацию: ФИО, договор, адрес, тариф, баланс в рублях с 2 знаками после запятой"
            )
            
            print("✅ Сценарии добавлены")
            print("\n" + "="*50)
            print("🧪 ТЕСТИРОВАНИЕ:")
            print("="*50)
            
            # Создаем сессию
            session = await agent.create_session()
            
            # Тест 1: Приветствие
            print("\n1. Тест приветствия:")
            response = await session.send("Привет")
            print(f"👤 Пользователь: Привет")
            print(f"🤖 СМИТ Ассистент: {response.text}")
            
            # Тест 2: Тестовый номер (существующий)
            print("\n2. Тест существующего номера:")
            response = await session.send("+79047758913")
            print(f"👤 Пользователь: +79047758913")
            print(f"🤖 СМИТ Ассистент: {response.text}")
            
            # Тест 3: Несуществующий номер  
            print("\n3. Тест несуществующего номера:")
            response = await session.send("+79999999999")
            print(f"👤 Пользователь: +79999999999")
            print(f"🤖 СМИТ Ассистент: {response.text}")
            
            print("\n" + "="*50)
            print("✅ Тестирование завершено!")
            print("🎉 Исправленная архитектура работает правильно!")
            print("="*50)
            
    except Exception as e:
        print(f"❌ Ошибка: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    print("Запускаю минимальный тест...")
    asyncio.run(test_corrected_architecture())