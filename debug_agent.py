#!/usr/bin/env python3
"""
Диагностика агента SMITAI - проверяем инструменты и guidelines
"""

import asyncio
import os
from dotenv import load_dotenv

load_dotenv()

import parlant.sdk as p

PARLANT_BASE_URL = os.getenv("PARLANT_BASE_URL", "http://127.0.0.1:8800")

async def debug_agent():
    """Диагностика агента SMITAI"""

    os.environ["PARLANT_BASE_URL"] = PARLANT_BASE_URL
    os.environ["PARLANT_MODE"] = "remote"

    print(f"Подключение к Parlant: {PARLANT_BASE_URL}")

    async with p.Server() as server:
        # Найдем агента SMITAI
        agents = await server.list_agents()
        smitai_agent = None

        print(f"Найдено агентов: {len(agents)}")
        for agent in agents:
            print(f"  - {agent.name}: {agent.id}")
            if agent.name == "SMITAI":
                smitai_agent = agent

        if not smitai_agent:
            print("ERROR: Агент SMITAI не найден!")
            return

        print(f"\n=== АГЕНТ SMITAI: {smitai_agent.id} ===")

        # Проверяем guidelines
        try:
            guidelines = await smitai_agent.list_guidelines()
            print(f"\nGuidelines ({len(guidelines)}):")
            for i, guideline in enumerate(guidelines, 1):
                print(f"{i}. Condition: {guideline.condition}")
                print(f"   Action: {guideline.action[:100]}...")
                if guideline.tools:
                    print(f"   Tools: {[tool.__name__ for tool in guideline.tools]}")
                print()
        except Exception as e:
            print(f"ERROR получение guidelines: {e}")

        # Проверяем доступные инструменты
        try:
            tools = await smitai_agent.list_tools()
            print(f"Tools ({len(tools)}):")
            for tool in tools:
                print(f"  - {tool.name}: {tool.description[:100]}...")
        except Exception as e:
            print(f"ERROR получение tools: {e}")

        # Проверяем термины
        try:
            terms = await smitai_agent.list_terms()
            print(f"\nTerms ({len(terms)}):")
            for term in terms:
                print(f"  - {term.name}: {term.description}")
        except Exception as e:
            print(f"ERROR получение terms: {e}")

if __name__ == "__main__":
    asyncio.run(debug_agent())