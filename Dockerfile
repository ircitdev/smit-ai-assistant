FROM python:3.11-slim

WORKDIR /app

# Установка системных зависимостей
RUN apt-get update && apt-get install -y \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Копирование файлов проекта
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Копирование основных файлов проекта
COPY smart_mock_parlant_server.py .
COPY tools_common.py .
COPY scenario_*.py .
COPY billing_api.py .
COPY amocrm_api.py .
COPY start_smitai_server.py .
COPY smitai_api_server.py .

# Копирование чат интерфейса
COPY chat/ ./chat/

# Создание директорий для логов и runtime
RUN mkdir -p logs runtime

# Переменные окружения
ENV PYTHONUNBUFFERED=1
ENV PORT=8000

# Открытие портов
EXPOSE 8000 8819

# Скрипт запуска
COPY docker-entrypoint.sh .
RUN chmod +x docker-entrypoint.sh

ENTRYPOINT ["./docker-entrypoint.sh"]