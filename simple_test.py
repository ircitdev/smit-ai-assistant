#!/usr/bin/env python3

import asyncio
import sys
import os
from dotenv import load_dotenv

load_dotenv()
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from tools_common import fetch_billing_by_phone
import parlant.sdk as p

class MockContext:
    pass

async def main():
    context = MockContext()
    phone = "+79371944417"

    try:
        result = await fetch_billing_by_phone(context, phone)
        data = result.data

        print("=== JSON ОТВЕТ ДЛЯ +79371944417 ===")
        print(f"found: {data.get('found')}")
        print(f"phone: {data.get('phone')}")

        if data.get('found'):
            print("Клиент НАЙДЕН:")
            print(f"fullname: {repr(data.get('fullname'))}")
            print(f"contract_number: {repr(data.get('contract_number'))}")
            print(f"address: {repr(data.get('address'))}")
            print(f"tariff: {repr(data.get('tariff'))}")
            print(f"balance: {data.get('balance')}")
        else:
            print("Клиент НЕ НАЙДЕН:")
            print(f"readable: {repr(data.get('readable'))}")

    except Exception as e:
        print(f"Ошибка: {repr(e)}")

if __name__ == "__main__":
    asyncio.run(main())