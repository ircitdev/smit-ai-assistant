#!/bin/bash

echo "Starting SMIT AI Assistant..."

# Создание необходимых директорий
mkdir -p logs runtime

# Запуск Parlant сервера в фоне
echo "Starting Parlant server..."
python smart_mock_parlant_server.py &

# Ожидание запуска сервера
sleep 5

# Запуск API сервера
echo "Starting API server..."
python smitai_api_server.py &

# Ожидание для всех процессов
wait