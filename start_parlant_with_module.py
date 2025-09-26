#!/usr/bin/env python3
"""
Запуск Parlant сервера с модулем SMITAI
"""

import os
import subprocess
import sys
from dotenv import load_dotenv

# Загружаем переменные окружения
load_dotenv()

def start_parlant_server():
    """Запускает Parlant сервер с модулем"""

    # Проверяем наличие API ключа
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key or api_key == "your_openai_api_key_here":
        print("ERROR: OPENAI_API_KEY не установлен в .env файле!")
        return False

    print(f"Запуск Parlant сервера с модулем smitai_parlant_module...")
    print(f"API ключ: {api_key[:20]}...")

    # Команда для запуска (абсолютный путь)
    server_path = os.path.abspath(".venv/Scripts/parlant-server.exe")
    cmd = [
        server_path,
        "run",
        "--openai",
        "--port", "8800",
        "--module", "smitai_parlant_module"
    ]

    # Устанавливаем переменные окружения
    env = os.environ.copy()
    env["OPENAI_API_KEY"] = api_key

    try:
        # Запускаем процесс
        print(f"Выполняем команду: {' '.join(cmd)}")
        process = subprocess.run(cmd, env=env, capture_output=True, text=True)

        print(f"Код возврата: {process.returncode}")
        if process.stdout:
            print(f"STDOUT:\n{process.stdout}")
        if process.stderr:
            print(f"STDERR:\n{process.stderr}")

        return process.returncode == 0

    except Exception as e:
        print(f"Ошибка запуска: {e}")
        return False

if __name__ == "__main__":
    success = start_parlant_server()
    if success:
        print("✅ Сервер запущен успешно!")
    else:
        print("❌ Ошибка запуска сервера!")
        sys.exit(1)