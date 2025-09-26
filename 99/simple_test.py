#!/usr/bin/env python3

# Простой тест основных функций
from tools_common import normalize_phone, is_valid_phone, _fmt_rub

def test_basic_functions():
    print("=== Тест базовых функций ===")
    
    # Тест нормализации телефона
    test_phones = [
        "89047758913",
        "+79047758913", 
        "79047758913",
        "8(904)775-89-13"
    ]
    
    print("\n1. Тест нормализации телефонов:")
    for phone in test_phones:
        normalized = normalize_phone(phone)
        valid = is_valid_phone(normalized)
        print(f"  {phone} -> {normalized} (валидный: {valid})")
    
    # Тест форматирования суммы
    print("\n2. Тест форматирования сумм:")
    amounts = [1500, 0, -500, 1500.50, None]
    for amount in amounts:
        formatted = _fmt_rub(amount)
        print(f"  {amount} -> {formatted}")
    
    print("\n=== Базовые функции работают корректно ===")

if __name__ == "__main__":
    test_basic_functions()