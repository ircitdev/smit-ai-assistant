# SMIT AI Assistant

🤖 **Интеллектуальный ассистент для интернет-провайдера СМИТ**

Профессиональная система автоматизированной поддержки клиентов с использованием современных AI технологий, интегрированная с биллингом, CRM и системой тикетов.

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Python 3.12+](https://img.shields.io/badge/python-3.12+-blue.svg)](https://www.python.org/downloads/)
[![Parlant SDK](https://img.shields.io/badge/Parlant-3.0+-green.svg)](https://parlant.io)

## 🏆 Основные достижения

- ✅ **Полностью настроенный AI агент** с поддержкой русского языка
- ✅ **9 интегрированных инструментов** для работы с клиентами
- ✅ **Веб-интерфейс** для чата с клиентами
- ✅ **REST API** для интеграции с внешними системами
- ✅ **Docker контейнеризация** для простого деплоя
- ✅ **Webhook система** для обработки событий FreeScout

## 🎯 Возможности

Intelligent customer service assistant for an internet service provider built with Parlant SDK.

## Features

- **Multi-scenario conversations**: New clients, support, debt collection, blocked customers
- **External integrations**: Billing system, Google Apps Script, FreeScout, amoCRM
- **Webhook support**: Real-time FreeScout integration
- **Comprehensive debt handling**: Multi-stage debt collection scenarios
- **Russian language support**: Native Russian customer interactions

## Architecture

- **Core Engine**: Parlant SDK with embedded server mode
- **Scenarios**: Modular conversation flows for different customer types
- **Integration Layer**: Unified access to external APIs
- **Webhook Server**: Handles incoming events from FreeScout

## Quick Start

### Prerequisites

```bash
# Install Python 3.8+
pip install parlant-sdk fastapi uvicorn httpx python-dotenv
```

### Configuration

1. Copy environment variables:
```bash
cp .env.example .env
```

2. Configure your API keys and endpoints in `.env`

### Running the Application

```bash
# Primary way (PowerShell)
.\run_smitai_dev.ps1

# Alternative - individual components
python start_smitai_server.py        # Parlant server
python smitai_api_server.py          # API server
```

## Key Components

### Scenario Files

- `scenario_entry.py` - Entry point, determines customer type
- `scenario_new_client.py` - New customer onboarding
- `scenario_support.py` - Technical support flow
- `scenario_debt.py` - Debt collection scenarios
- `scenario_blocked_promise.py` - Blocked customers with overdue payments

### Integration Tools

- `tools_common.py` - Unified external API access
- `billing_api.py` - Billing system integration
- `amocrm_api.py` - CRM operations

### Webhook Integration

FreeScout webhook endpoint: `http://assistant.smit34.ru/webhooks/freescout`

## Testing

```bash
# Test webhook functionality
curl -X POST http://assistant.smit34.ru/webhooks/freescout -H "Content-Type: application/json" -d '{"test": "data"}'

# Test debt scenarios
python test_debt_scenario.py

# Test address coverage
python test_moscow_address.py
```

## External Integrations

- **Billing System**: `bill.smit34.ru` - Customer data and payment management
- **Google Apps Script**: Coverage zones, tariffs, appointment scheduling
- **FreeScout**: Support ticket creation and management
- **amoCRM**: Sales and support pipeline management

## Pipeline Structure

- **B2C**: NEW → COVERED → PLAN → ACTIVE/NO_COVER
- **SUPPORT**: NEW → DIAG → PLAN → DONE
- **DEBT**: NEW → PAY → DONE
- **B2B**: NEW → KP → PLAN → ACTIVE

## Production Deployment

The webhook server runs on production server `83.166.247.130`:

```bash
# Service management
systemctl status freescout-webhooks
systemctl restart freescout-webhooks
systemctl reload nginx

# View logs
journalctl -u freescout-webhooks -f
```

## Development

See `CLAUDE.md` for detailed development guidelines and Claude Code integration instructions.

## License

Private project for SMIT ISP.