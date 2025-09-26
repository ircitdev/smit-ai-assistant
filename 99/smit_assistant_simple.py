# Simple version of SMIT Assistant for demonstration
import os
import asyncio
from dotenv import load_dotenv

# Load environment variables
load_dotenv(".env")

# Set Parlant environment
os.environ.setdefault("PARLANT_MODE", (os.getenv("PARLANT_MODE") or "embedded").strip().lower())
os.environ.setdefault("PARLANT_BASE_URL", os.getenv("PARLANT_BASE_URL") or "http://127.0.0.1:8800")

print("[init] SMIT AI Assistant (Simple Version)")
print(f"[init] Mode: {os.getenv('PARLANT_MODE')}")
print(f"[init] Base URL: {os.getenv('PARLANT_BASE_URL')}")

try:
    import parlant.sdk as p
    
    # Simple working tool
    @p.tool
    async def get_working_hours(context: p.ToolContext) -> p.ToolResult:
        return p.ToolResult(data="Ежедневно 08:00–21:45, техподдержка 24/7. Тел.: +7 (8442) 61-00-00")
    
    # Simple phone validation
    @p.tool  
    async def validate_phone(context: p.ToolContext, phone: str) -> p.ToolResult:
        """Validates phone number format"""
        import re
        phone_clean = re.sub(r'\D', '', phone)
        if phone_clean.startswith('79') and len(phone_clean) == 11:
            return p.ToolResult(data={
                "valid": True, 
                "normalized": f"+{phone_clean}",
                "message": "Номер корректен"
            })
        elif phone_clean.startswith('8') and len(phone_clean) == 11:
            normalized = f"+7{phone_clean[1:]}"
            return p.ToolResult(data={
                "valid": True,
                "normalized": normalized, 
                "message": "Номер нормализован"
            })
        else:
            return p.ToolResult(data={
                "valid": False,
                "message": "Неверный формат номера. Ожидается +79XXXXXXXXX"
            })

    async def create_simple_agent(server):
        print("[init] Создание агента...")
        
        # Create or retrieve agent
        try:
            # Try to find existing agent
            agent = None
            try:
                agents = await server.list_agents()
                for a in agents or []:
                    if getattr(a, "name", "") == "SMITAI-SIMPLE":
                        agent = a
                        break
            except:
                pass
                
            if agent:
                print("[init] Агент найден, переиспользую существующий")
            else:
                agent = await server.create_agent(name="SMITAI-SIMPLE", description="SMIT AI Assistant (Simple Version)")
                print("[init] Создан новый агент")
        except Exception as e:
            print(f"[error] Ошибка создания агента: {e}")
            agent = await server.create_agent(name="SMITAI-SIMPLE", description="SMIT AI Assistant (Simple Version)")
        
        # Add simple guidelines
        print("[init] Регистрация сценариев...")
        
        await agent.create_guideline(
            condition="Пользователь приветствует или начинает диалог",
            action=(
                "Поприветствуй клиента СМИТ! Представься как AI-ассистент интернет-провайдера СМИТ. "
                "Попроси номер телефона для проверки договора в формате +79XXXXXXXXX."
            )
        )
        
        await agent.create_guideline(
            condition="Пользователь ввел номер телефона",
            action="Проверь формат номера с помощью validate_phone(phone).",
            tools=[validate_phone]
        )
        
        await agent.create_guideline(
            condition="Пользователь спрашивает о режиме работы",
            action="Сообщи часы работы с помощью get_working_hours().",
            tools=[get_working_hours]
        )
        
        await agent.create_guideline(
            condition="Номер телефона корректен",
            action=(
                "Поблагодари за корректный номер. Сообщи что в полной версии здесь "
                "будет проверка в биллинге и определение дальнейшего сценария "
                "(новый клиент / существующий / с долгом)."
            )
        )
        
        await agent.create_guideline(
            condition="Номер телефона некорректен", 
            action="Вежливо попроси ввести номер в правильном формате +79XXXXXXXXX."
        )
        
        print(f"[ok] Агент '{agent.name}' готов к работе!")
        print("[info] Для взаимодействия с агентом используйте Parlant Web UI")
        return agent

    async def main():
        print("[start] Запуск SMIT Assistant (Simple Version)...")
        
        # Create server and agent
        async with p.Server() as server:
            print("[ok] Embedded Parlant запущен.")
            agent = await create_simple_agent(server)
            
            print("[ready] Ассистент запущен и готов к работе!")
            print("[info] Доступные инструменты:")
            print("  - validate_phone: валидация телефонных номеров")
            print("  - get_working_hours: часы работы")
            print("")
            print("[info] Для остановки нажмите Ctrl+C")
            
            # Keep running
            try:
                while True:
                    await asyncio.sleep(1)
            except KeyboardInterrupt:
                print("\n[stop] Остановка ассистента...")
                print("[bye] До свидания!")

    if __name__ == "__main__":
        asyncio.run(main())
        
except ImportError as e:
    print(f"[error] Не удалось импортировать Parlant SDK: {e}")
    print("[info] Убедитесь что Parlant SDK установлен: pip install parlant")
except Exception as e:
    print(f"[error] Ошибка запуска: {e}")
    import traceback
    traceback.print_exc()