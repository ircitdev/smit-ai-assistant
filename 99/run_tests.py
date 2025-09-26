#!/usr/bin/env python3
"""
Скрипт для запуска тестов SMIT AI Assistant
"""
import os
import sys
import subprocess
import argparse
from pathlib import Path

def run_command(cmd, description=""):
    """Выполнить команду и вернуть результат"""
    if description:
        print(f"[RUN] {description}")
    
    print(f"[CMD] {' '.join(cmd)}")
    
    try:
        result = subprocess.run(cmd, check=True, capture_output=True, text=True)
        print("[OK] Команда выполнена успешно")
        if result.stdout:
            print(result.stdout)
        return True
    except subprocess.CalledProcessError as e:
        print(f"[ERROR] Команда завершилась с кодом {e.returncode}")
        if e.stdout:
            print("STDOUT:")
            print(e.stdout)
        if e.stderr:
            print("STDERR:")
            print(e.stderr)
        return False

def check_dependencies():
    """Проверить что тестовые зависимости установлены"""
    try:
        import pytest
        import pytest_asyncio
        import pytest_mock
        import pytest_cov
        print("[OK] Все тестовые зависимости найдены")
        return True
    except ImportError as e:
        print(f"[ERROR] Не найдена зависимость: {e}")
        print("Установите зависимости: pip install -r test_requirements.txt")
        return False

def main():
    parser = argparse.ArgumentParser(description="Запуск тестов SMIT AI Assistant")
    parser.add_argument("--unit", action="store_true", help="Запустить только unit тесты")
    parser.add_argument("--integration", action="store_true", help="Запустить только интеграционные тесты")
    parser.add_argument("--coverage", action="store_true", help="Показать покрытие кода")
    parser.add_argument("--verbose", "-v", action="store_true", help="Подробный вывод")
    parser.add_argument("--parallel", "-n", type=int, help="Количество параллельных процессов")
    parser.add_argument("--markers", "-m", type=str, help="Запустить тесты с определенными маркерами")
    parser.add_argument("--install-deps", action="store_true", help="Установить тестовые зависимости")
    
    args = parser.parse_args()
    
    # Переходим в директорию проекта
    project_dir = Path(__file__).parent
    os.chdir(project_dir)
    
    print(f"[INFO] Рабочая директория: {project_dir}")
    
    # Установка зависимостей если нужно
    if args.install_deps:
        if not run_command([sys.executable, "-m", "pip", "install", "-r", "test_requirements.txt"], 
                          "Установка тестовых зависимостей"):
            return 1
    
    # Проверка зависимостей
    if not check_dependencies():
        print("\n[HINT] Попробуйте запустить с флагом --install-deps")
        return 1
    
    # Формируем команду pytest
    cmd = [sys.executable, "-m", "pytest"]
    
    # Определяем какие тесты запускать
    if args.unit:
        cmd.append("tests/unit/")
        print("[INFO] Запускаются только unit тесты")
    elif args.integration:
        cmd.append("tests/integration/")
        print("[INFO] Запускаются только интеграционные тесты")
    else:
        cmd.append("tests/")
        print("[INFO] Запускаются все тесты")
    
    # Добавляем флаги
    if args.verbose:
        cmd.append("-v")
    
    if args.parallel:
        cmd.extend(["-n", str(args.parallel)])
    
    if args.markers:
        cmd.extend(["-m", args.markers])
    
    if args.coverage:
        cmd.extend(["--cov=.", "--cov-report=html", "--cov-report=term-missing"])
    
    # Запускаем тесты
    success = run_command(cmd, "Запуск тестов")
    
    if success:
        print("\n[SUCCESS] Все тесты прошли успешно!")
        if args.coverage:
            print("[INFO] Отчет о покрытии сохранен в htmlcov/index.html")
        return 0
    else:
        print("\n[FAILED] Некоторые тесты не прошли")
        return 1

if __name__ == "__main__":
    sys.exit(main())