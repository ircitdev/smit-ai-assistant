#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import re

# Старое регулярное выражение
OLD_ADDR_HOUSE_RE = re.compile(r"(,?\s*(д\.?|дом)\s*[^\s,]+)$", re.IGNORECASE)

# Новое исправленное регулярное выражение
NEW_ADDR_HOUSE_RE = re.compile(r"(,?\s*(д\.?|дом|кв\.?|квартира|корп\.?|корпус|стр\.?|строение)\s*[^\s,]+)+$", re.IGNORECASE)

def clean_address_old(address: str) -> str:
    """Функция очистки со старым регулярным выражением"""
    s = (address or "").strip()
    s = OLD_ADDR_HOUSE_RE.sub("", s)
    return s

def clean_address_new(address: str) -> str:
    """Функция очистки с новым регулярным выражением"""
    s = (address or "").strip()
    s = NEW_ADDR_HOUSE_RE.sub("", s)
    return s

# Тестовые адреса
test_addresses = [
    "Москва, ул. Тверская, д. 1, кв. 10",
    "Светлоярский район, Червлёное, ул. Абрикосовая д. 9",
    "Волгоград, пр-т Ленина, д. 15, корп. 2, кв. 45",
    "СПб, Невский пр., дом 100, стр. 1",
    "Волгоград, ул. Советская, 5",
    "г. Москва, ул. Пушкина, д. 10, корп. А, кв. 25"
]

print("=== ТЕСТИРОВАНИЕ ОЧИСТКИ АДРЕСОВ ===\n")

for addr in test_addresses:
    old_result = clean_address_old(addr)
    new_result = clean_address_new(addr)

    print(f"Исходный адрес: {addr}")
    print(f"Старый результат: '{old_result}'")
    print(f"Новый результат:  '{new_result}'")
    print(f"Исправлено: {'✓' if old_result != new_result else '✗'}")
    print("-" * 60)