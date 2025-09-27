# Руководство по установке SMIT AI Assistant

## 📋 Системные требования

### Минимальные требования
- **ОС**: Ubuntu 20.04+ / CentOS 8+ / Windows 10+
- **Python**: 3.12+
- **RAM**: 2GB минимум, 4GB рекомендуется
- **Диск**: 10GB свободного места
- **Сеть**: Стабильное интернет-соединение

### Зависимости
- `nginx` (для продакшен)
- `systemd` (для автозапуска сервисов)
- `git`
- `python3-venv`

## 🔧 Установка в среде разработки

### 1. Подготовка окружения

#### Ubuntu/Debian
```bash
sudo apt update
sudo apt install python3.12 python3.12-venv python3-pip git nginx
```

#### CentOS/RHEL
```bash
sudo dnf update
sudo dnf install python3.12 python3-pip git nginx
```

#### Windows
```powershell
# Установить Python 3.12 с python.org
# Установить Git
# Установить Visual Studio Code (рекомендуется)
```

### 2. Клонирование репозитория

```bash
git clone https://github.com/ircitdev/smit-ai-assistant.git
cd smit-ai-assistant
```

### 3. Создание виртуального окружения

```bash
python3.12 -m venv .venv

# Linux/Mac
source .venv/bin/activate

# Windows
.venv\Scripts\activate
```

### 4. Установка зависимостей

```bash
pip install --upgrade pip
pip install -r requirements.txt
```

### 5. Конфигурация

```bash
# Копировать шаблон конфигурации
cp .env.example .env

# Отредактировать конфигурацию
nano .env  # или любой другой редактор
```

#### Обязательные настройки в .env

```bash
# OpenAI
OPENAI_API_KEY=sk-your_openai_key_here

# Если требуется прокси для OpenAI
OPENAI_PROXY_URL=user:password@proxy_host:port

# Биллинг СМИТ
BILLING_BASE_URL=https://billing.smit34.ru/api
BILLING_API_TOKEN=your_billing_token

# Parlant
PARLANT_BASE_URL=http://127.0.0.1:8800
PARLANT_ENV=development

# FreeScout
FREESCOUT_URL=https://support.smit34.ru
FREESCOUT_API_KEY=your_freescout_key
FREESCOUT_WEBHOOK_SECRET=your_webhook_secret

# amoCRM
AMO_BASE_URL=https://yourdomain.amocrm.ru
AMO_ACCESS_TOKEN=your_amo_token
```

### 6. Тестовый запуск

#### Windows
```powershell
.\run_smitai_dev.ps1
```

#### Linux/Mac
```bash
# Терминал 1: Parlant сервер
python -m parlant.server run --openai --port 8800 --module smitai_parlant_module

# Терминал 2: API сервер
python smitai_api_server.py

# Терминал 3: Webhook сервер
python webhooks_freescout.py
```

### 7. Проверка работоспособности

```bash
# Проверка API
curl http://localhost:8803/healthz

# Проверка Parlant
curl http://localhost:8800/agents

# Проверка веб-интерфейса
# Откройте браузер: http://localhost:8803
```

## 🌐 Продакшен установка

### 1. Подготовка сервера

```bash
# Обновление системы
sudo apt update && sudo apt upgrade -y

# Установка зависимостей
sudo apt install python3.12 python3.12-venv nginx certbot python3-certbot-nginx git htop

# Создание пользователя для приложения
sudo useradd -m -s /bin/bash smitai
sudo usermod -aG sudo smitai
```

### 2. Клонирование и настройка

```bash
# Переключение на пользователя smitai
sudo su - smitai

# Клонирование
git clone https://github.com/ircitdev/smit-ai-assistant.git
cd smit-ai-assistant

# Виртуальное окружение
python3.12 -m venv .venv
source .venv/bin/activate

# Зависимости
pip install --upgrade pip
pip install -r requirements.txt

# Конфигурация
cp .env.example .env
nano .env  # Заполнить продакшен настройки
```

### 3. Настройка Nginx

```bash
# Создание конфигурации сайта
sudo nano /etc/nginx/sites-available/smitai-assistant
```

```nginx
server {
    server_name your-domain.com;
    root /var/www/your-domain.com;
    index index.html;

    # API endpoints
    location /api/ {
        proxy_pass http://127.0.0.1:8803/;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_read_timeout 300;
        proxy_connect_timeout 300;
        proxy_send_timeout 300;
    }

    # Parlant API
    location /parlant/ {
        proxy_pass http://127.0.0.1:8800/;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_read_timeout 300;
        proxy_connect_timeout 300;
        proxy_send_timeout 300;
    }

    # OpenAPI docs
    location /openapi.json {
        proxy_pass http://127.0.0.1:8800/openapi.json;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }

    # Webhooks
    location /webhooks/freescout {
        proxy_pass http://127.0.0.1:8819;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_read_timeout 300;
        proxy_connect_timeout 300;
        proxy_send_timeout 300;
    }

    # Статические файлы
    location / {
        try_files $uri $uri/ =404;
        add_header Cache-Control "public, max-age=3600";
    }

    # Логи
    access_log /var/log/nginx/smitai.access.log;
    error_log /var/log/nginx/smitai.error.log;

    listen 80;
}
```

```bash
# Активация сайта
sudo ln -s /etc/nginx/sites-available/smitai-assistant /etc/nginx/sites-enabled/
sudo nginx -t
sudo systemctl reload nginx
```

### 4. SSL сертификат

```bash
# Получение Let's Encrypt сертификата
sudo certbot --nginx -d your-domain.com

# Автообновление
sudo crontab -e
# Добавить: 0 12 * * * /usr/bin/certbot renew --quiet
```

### 5. Systemd сервисы

#### Parlant сервер
```bash
sudo nano /etc/systemd/system/smitai-parlant.service
```

```ini
[Unit]
Description=SMITAI Parlant Server
After=network.target

[Service]
Type=simple
User=smitai
Group=smitai
WorkingDirectory=/home/smitai/smit-ai-assistant
Environment=PATH=/home/smitai/smit-ai-assistant/.venv/bin
Environment=OPENAI_API_KEY=your_key_here
Environment=HTTP_PROXY=http://user:pass@proxy:port
Environment=HTTPS_PROXY=http://user:pass@proxy:port
ExecStart=/home/smitai/smit-ai-assistant/.venv/bin/parlant-server run --openai --port 8800 --module smitai_parlant_module
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

#### API сервер
```bash
sudo nano /etc/systemd/system/smitai-api.service
```

```ini
[Unit]
Description=SMITAI API Server
After=network.target

[Service]
Type=simple
User=smitai
Group=smitai
WorkingDirectory=/home/smitai/smit-ai-assistant
Environment=PATH=/home/smitai/smit-ai-assistant/.venv/bin
ExecStart=/home/smitai/smit-ai-assistant/.venv/bin/python smitai_api_server.py
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

#### Webhook сервер
```bash
sudo nano /etc/systemd/system/smitai-webhooks.service
```

```ini
[Unit]
Description=SMITAI Webhooks Server
After=network.target

[Service]
Type=simple
User=smitai
Group=smitai
WorkingDirectory=/home/smitai/smit-ai-assistant
Environment=PATH=/home/smitai/smit-ai-assistant/.venv/bin
ExecStart=/home/smitai/smit-ai-assistant/.venv/bin/python webhooks_freescout.py
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

### 6. Запуск сервисов

```bash
# Перезагрузка systemd
sudo systemctl daemon-reload

# Включение автозапуска
sudo systemctl enable smitai-parlant
sudo systemctl enable smitai-api
sudo systemctl enable smitai-webhooks

# Запуск сервисов
sudo systemctl start smitai-parlant
sudo systemctl start smitai-api
sudo systemctl start smitai-webhooks

# Проверка статуса
sudo systemctl status smitai-parlant
sudo systemctl status smitai-api
sudo systemctl status smitai-webhooks
```

### 7. Проверка работы

```bash
# Проверка портов
sudo netstat -tlnp | grep -E "880[03]|8819"

# Проверка API
curl https://your-domain.com/api/healthz

# Проверка логов
sudo journalctl -u smitai-parlant -f
sudo journalctl -u smitai-api -f
sudo journalctl -u smitai-webhooks -f
```

## 🔄 Обновление системы

### 1. Резервное копирование

```bash
# Создание бекапа
sudo systemctl stop smitai-*
cd /home/smitai
tar -czf smitai-backup-$(date +%Y%m%d).tar.gz smit-ai-assistant/
```

### 2. Обновление кода

```bash
cd /home/smitai/smit-ai-assistant
git pull origin main

# Обновление зависимостей
source .venv/bin/activate
pip install --upgrade -r requirements.txt
```

### 3. Перезапуск сервисов

```bash
sudo systemctl restart smitai-parlant
sudo systemctl restart smitai-api
sudo systemctl restart smitai-webhooks

# Проверка
sudo systemctl status smitai-*
```

## 🐛 Устранение неполадок

### Частые проблемы

#### 1. Parlant сервер не запускается
```bash
# Проверка логов
sudo journalctl -u smitai-parlant -n 50

# Проверка OpenAI ключа
echo $OPENAI_API_KEY

# Проверка прокси (если используется)
curl --proxy http://user:pass@proxy:port https://api.openai.com/v1/models
```

#### 2. API недоступен
```bash
# Проверка порта
sudo netstat -tlnp | grep 8803

# Проверка процесса
ps aux | grep smitai_api_server

# Проверка логов
tail -f /home/smitai/smit-ai-assistant/smitai_api.log
```

#### 3. Nginx ошибки
```bash
# Проверка конфигурации
sudo nginx -t

# Проверка логов
sudo tail -f /var/log/nginx/smitai.error.log

# Перезагрузка
sudo systemctl reload nginx
```

#### 4. SSL проблемы
```bash
# Проверка сертификата
sudo certbot certificates

# Обновление сертификата
sudo certbot renew

# Проверка конфигурации SSL
openssl s_client -connect your-domain.com:443
```

### Мониторинг

#### Скрипт проверки статуса
```bash
#!/bin/bash
# /home/smitai/check_status.sh

echo "=== SMITAI Status Check ==="
echo "Date: $(date)"
echo ""

# Проверка сервисов
for service in smitai-parlant smitai-api smitai-webhooks; do
    if systemctl is-active --quiet $service; then
        echo "✅ $service: Running"
    else
        echo "❌ $service: Stopped"
    fi
done

echo ""

# Проверка портов
for port in 8800 8803 8819; do
    if ss -tlnp | grep -q :$port; then
        echo "✅ Port $port: Open"
    else
        echo "❌ Port $port: Closed"
    fi
done

echo ""

# Проверка API
if curl -s -f http://localhost:8803/healthz > /dev/null; then
    echo "✅ API Health: OK"
else
    echo "❌ API Health: Failed"
fi
```

```bash
chmod +x /home/smitai/check_status.sh

# Добавление в cron для регулярной проверки
crontab -e
# Добавить: */5 * * * * /home/smitai/check_status.sh >> /home/smitai/status.log
```

## 📞 Поддержка

При возникновении проблем:

1. Проверьте логи сервисов
2. Убедитесь в правильности конфигурации
3. Проверьте сетевое соединение
4. Создайте Issue в GitHub репозитории с детальным описанием проблемы

**Контакты**: support@ircit.dev