# SMIT AI Assistant 🤖

[![Production Status](https://img.shields.io/badge/status-production-success)](https://assistant.smit34.ru)
[![Parlant SDK](https://img.shields.io/badge/Parlant-3.0.2-blue)](https://parlant.io)
[![Python](https://img.shields.io/badge/Python-3.12-blue)](https://www.python.org/)
[![License](https://img.shields.io/badge/license-MIT-green)](LICENSE)

Интеллектуальный ассистент для автоматизации клиентского сервиса интернет-провайдера СМИТ. Система построена на базе **Parlant SDK 3.0** и интегрирована с множеством внешних сервисов для полной автоматизации процессов обслуживания клиентов.

🌐 **Production:** https://assistant.smit34.ru
📊 **Отчет:** https://assistant.smit34.ru/reports/

---

## 📋 Содержание

- [Возможности](#-возможности)
- [Архитектура](#-архитектура)
- [Сценарии работы](#-сценарии-работы)
- [Интеграции](#-интеграции)
- [Установка](#-установка)
- [API](#-api)
- [Production Deployment](#-production-deployment)

---

## 🎯 Возможности

### Основной функционал

- ✅ **Автоматическая проверка договоров** - поиск клиента по номеру телефона в биллинге
- ✅ **Маршрутизация по сценариям** - автоматическое определение типа клиента
- ✅ **Проверка зоны покрытия** - определение доступности услуг по адресу
- ✅ **Показ тарифов** - актуальная информация о тарифных планах
- ✅ **Создание заявок** - автоматическое создание лидов в amoCRM
- ✅ **Техническая поддержка** - диагностика проблем, создание тикетов
- ✅ **Работа с задолженностью** - информирование, обещанные платежи
- ✅ **Мониторинг аварий** - оповещение о сбоях в сети

### Технические особенности

- 🔧 **12 Guidelines** - гибкая система правил поведения агента
- 🛠️ **8 Tools** - интегрированные функции для работы с внешними системами
- 🏷️ **Tag-based routing** - умная маршрутизация запросов
- ⚡ **Async operations** - высокая производительность
- 🔒 **SSL/TLS** - безопасное соединение через HTTPS
- 📊 **Structured logging** - детальное логирование

---

## 🏗️ Архитектура

### Компоненты системы

```
┌─────────────────────────────────────────────────────────┐
│                    Client Interface                      │
│  (Web UI, API, Webhooks)                                │
└────────────────┬────────────────────────────────────────┘
                 │
┌────────────────▼────────────────────────────────────────┐
│              Parlant Server (Port 8800)                  │
│  ┌──────────────────────────────────────────────────┐  │
│  │         SMITAI Agent (ejDfxzfZyP)                │  │
│  │  ┌────────────────────────────────────────────┐  │  │
│  │  │  12 Guidelines (tagged: smitai)            │  │  │
│  │  │  - Entry Scenario (8)                      │  │  │
│  │  │  - New Client (4)                          │  │  │
│  │  │  - Support (2)                             │  │  │
│  │  │  - Debt (1)                                │  │  │
│  │  └────────────────────────────────────────────┘  │  │
│  │                                                    │  │
│  │  ┌────────────────────────────────────────────┐  │  │
│  │  │  8 Tools (from tools_common.py)            │  │  │
│  │  └────────────────────────────────────────────┘  │  │
│  └──────────────────────────────────────────────────┘  │
└────────────────┬────────────────────────────────────────┘
                 │
┌────────────────▼────────────────────────────────────────┐
│              External Services                           │
│  ┌──────────┬──────────┬──────────┬──────────────────┐ │
│  │ Billing  │ amoCRM   │FreeScout │ Google Apps      │ │
│  │   API    │   API    │   API    │   Script         │ │
│  └──────────┴──────────┴──────────┴──────────────────┘ │
└─────────────────────────────────────────────────────────┘
```

### Технологии

**Backend:**
- Python 3.12
- Parlant SDK 3.0.2
- FastAPI / Uvicorn
- httpx (async HTTP)

**Infrastructure:**
- Ubuntu Server
- Nginx 1.24.0
- Systemd
- Let's Encrypt SSL

**External APIs:**
- OpenAI API
- Billing REST API
- amoCRM REST API v4
- FreeScout API
- Google Apps Script

---

## 🎬 Сценарии работы

### 1. Entry Scenario (Входной сценарий)

**Алгоритм:**
1. Приветствие клиента
2. Запрос номера телефона (+79XXXXXXXXX)
3. Проверка в биллинге (`fetch_billing_by_phone`)
4. Маршрутизация:
   - **Договор не найден** → New Client Scenario
   - **Баланс < 0** → Debt Scenario
   - **Баланс ≥ 0** → Проверка аварий → Support Scenario

**Guidelines:** 8

### 2. New Client Scenario (Новый клиент)

**Алгоритм:**
1. Запрос адреса подключения
2. Проверка зоны покрытия (`check_address_gas`)
3. Если в зоне: показ тарифов + создание лида в amoCRM
4. Если вне зоны: запись на обратный звонок

**Guidelines:** 4

### 3. Support Scenario (Техподдержка)

**Алгоритм:**
1. Сбор информации о проблеме
2. Диагностика оборудования (`ping_router`)
3. Создание тикета в FreeScout при необходимости

**Guidelines:** 2

### 4. Debt Scenario (Задолженность)

**Алгоритм:**
1. Информирование о размере задолженности
2. Предложение оплаты или обещанного платежа
3. Активация обещанного платежа (`promise_payment`)

**Guidelines:** 1

---

## 🔌 Интеграции

### Биллинг (bill.smit34.ru)
- `fetch_billing_by_phone(phone)` - поиск договора по номеру телефона
- Производительность: 1-2 секунды

### amoCRM
- API Version: v4
- Pipelines: B2C, SUPPORT, DEBT, B2B
- `create_lead_amocrm()`, `amocrm_update_lead()`, `amocrm_add_note_to_lead()`

### FreeScout
- `create_freescout_ticket()` - создание тикетов поддержки
- Webhooks: `https://assistant.smit34.ru/webhooks/freescout`

### Google Apps Script
- `check_address_gas()` - проверка покрытия
- `get_tariffs_gas()` - получение тарифов
- `check_outage_gas()` - проверка аварий

---

## 🚀 Установка

### Требования

- Python 3.12+
- Git

### Клонирование

```bash
git clone https://github.com/ircitdev/smit-ai-assistant.git
cd smit-ai-assistant
```

### Установка зависимостей

```bash
python -m venv .venv
.venv\Scripts\activate  # Windows
pip install parlant-sdk httpx python-dotenv fastapi uvicorn
```

### Конфигурация

Создайте `.env` файл:

```env
OPENAI_API_KEY=your_key
PARLANT_BASE_URL=http://localhost:8800
BILLING_API_URL=https://bill.smit34.ru
AMO_SUBDOMAIN=your_subdomain
AMO_ACCESS_TOKEN=your_token
FREESCOUT_API_URL=https://your-freescout.com
GOOGLE_SHEETS_LINK=https://script.google.com/...
```

### Запуск

```bash
# Windows
.\run_smitai_dev.ps1

# Linux
.venv/bin/parlant-server run --openai --port 8800 --module smitai_parlant_module
```

---

## 📡 API

### REST API

**Base URL:** `https://assistant.smit34.ru`

#### Создание сессии

```http
POST /sessions
Content-Type: application/json

{
  "agent_id": "ejDfxzfZyP",
  "customer_id": "customer123"
}
```

#### Отправка сообщения

```http
POST /sessions/{session_id}/events
Content-Type: application/json

{
  "message": "Здравствуйте",
  "kind": "message"
}
```

#### Получение guidelines

```http
GET /guidelines?tags=smitai
```

---

## 🌐 Production Deployment

### Systemd Service

`/etc/systemd/system/smitai-parlant.service`:

```ini
[Unit]
Description=SMITAI Parlant Server
After=network.target

[Service]
Type=simple
WorkingDirectory=/root/bots/smit/assistant
ExecStart=/root/bots/smit/assistant/.venv/bin/parlant-server run --openai --port 8800 --module smitai_parlant_module
Restart=always
StandardOutput=append:/root/bots/smit/assistant/logs/parlant.log

[Install]
WantedBy=multi-user.target
```

### Команды управления

```bash
# Запуск
systemctl start smitai-parlant

# Статус
systemctl status smitai-parlant

# Логи
journalctl -u smitai-parlant -f
```

---

## 📊 Производительность

| Метрика | Значение |
|---------|----------|
| Время ответа биллинга | 1-2 сек |
| Guidelines в памяти | 12 |
| Tools зарегистрировано | 8 |
| Concurrent sessions | 50+ |

---

## 📄 Документация

- **CLAUDE.md** - руководство для разработчиков
- **PROJECT_DOCS.md** - проектная документация
- **Отчет:** https://assistant.smit34.ru/reports/

---

## 📞 Контакты

- **Production:** https://assistant.smit34.ru
- **Repository:** https://github.com/ircitdev/smit-ai-assistant
- **Issues:** https://github.com/ircitdev/smit-ai-assistant/issues

---

**Версия:** 1.0.0
**Статус:** ✅ Production Ready
**Дата обновления:** 12 октября 2025