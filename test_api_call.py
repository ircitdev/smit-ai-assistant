#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import asyncio
import sys
sys.path.append('.')

from tools_common import clean_address_for_check

# Тестируем функцию очистки адреса
test_address = "Москва, ул. Тверская, д. 1, кв. 10"
cleaned = clean_address_for_check(test_address)

print(f"Исходный адрес: {test_address}")
print(f"Очищенный адрес: {cleaned}")
print(f"Правильно очищен: {'ДА' if cleaned == 'Москва, ул. Тверская' else 'НЕТ'}")