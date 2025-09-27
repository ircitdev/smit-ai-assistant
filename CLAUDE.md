# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

This is a **SMIT AI Assistant** project - an intelligent customer service assistant for an internet service provider. The system uses Parlant SDK for conversational AI and integrates with multiple external systems:

- **Billing system** (`bill.smit34.ru`)
- **Google Apps Script** (coverage zones, tariffs, appointment slots)
- **FreeScout** (support ticketing)
- **amoCRM** (sales and support pipelines)

## Architecture

The system follows a scenario-based architecture:

- **Core Engine**: Parlant SDK with embedded server mode
- **Scenarios**: Modular conversation flows for different customer types
- **Integration Layer**: `tools_common.py` provides unified access to external APIs
- **Webhook Server**: Handles incoming events from FreeScout
- **Configuration**: Environment variables in `.env` file

### Key Scenario Files

- `scenario_entry.py` - Entry point, determines customer type
- `scenario_new_client.py` - Handles new customer onboarding
- `scenario_support.py` - Technical support flow
- `scenario_debt.py` - Debt collection scenarios
- `scenario_blocked_promise.py` - Blocked customers with overdue payments

## Common Development Commands

### Starting the Development Environment
```bash
# Primary way to run the system (PowerShell)
.\run_smitai_dev.ps1

# Alternative - run individual components
python start_smitai_server.py        # Starts Parlant server with SMITAI agent
python smitai_api_server.py          # API server (client-only mode)

# FreeScout webhooks (production server only)
systemctl start freescout-webhooks   # Start webhook server
systemctl status freescout-webhooks  # Check webhook server status
systemctl restart freescout-webhooks # Restart webhook server
systemctl reload nginx               # Reload nginx configuration
```

### Testing
```bash
# Run tests (if available)
python -m pytest

# Test webhook functionality
curl -X POST http://assistant.smit34.ru/webhooks/freescout -H "Content-Type: application/json" -d '{"test": "data"}'
curl -X POST http://127.0.0.1:8819/webhooks/freescout -H "Content-Type: application/json" -d '{"test": "data"}'
```

### Environment Setup
```bash
# Create virtual environment
python -m venv .venv

# Activate (Windows)
.venv\Scripts\activate

# Install dependencies (check for requirements.txt or install manually)
pip install parlant-sdk fastapi uvicorn httpx python-dotenv
```

## Key Integration Points

### External APIs (via tools_common.py)
- `fetch_billing_by_phone(phone)` - Customer lookup in billing
- `check_address_gas(address)` - Coverage area verification
- `check_outage_gas(address)` - Service outage detection
- `create_lead_amocrm(payload)` - CRM lead management
- `create_freescout_ticket(...)` - Support ticket creation
- `ping_router(contract_number)` - Network diagnostics
- `promise_payment(...)` - Payment promise handling

### amoCRM Pipeline Structure
- **B2C**: NEW → COVERED → PLAN → ACTIVE/NO_COVER
- **SUPPORT**: NEW → DIAG → PLAN → DONE
- **DEBT**: NEW → PAY → DONE
- **B2B**: NEW → KP → PLAN → ACTIVE

## Configuration

Critical environment variables in `.env`:
- `OPENAI_API_KEY` - OpenAI API access
- `OPENAI_PROXY_URL` - Proxy for OpenAI API connections (format: user:pass@host:port)
- `PARLANT_BASE_URL` - Parlant server endpoint
- `FREESCOUT_*` - FreeScout integration
- `FREESCOUT_WEBHOOK_SECRET` - Secret for webhook signature validation
- `WEBHOOK_HOST` / `WEBHOOK_PORT` - Webhook server configuration
- `AMO_*` - amoCRM integration settings
- `GOOGLE_SHEETS_LINK` - Google Apps Script endpoint

### FreeScout Webhook Integration

The system includes a dedicated webhook server for FreeScout events:

**Production Webhook Endpoint:**
- **URL**: `http://assistant.smit34.ru/webhooks/freescout`
- **Secret**: `0c0decd6538a08bb6e9befa2e5fd9b1e` (from FREESCOUT_WEBHOOK_SECRET)
- **Server**: Nginx proxy → localhost:8819
- **Systemd Service**: `freescout-webhooks.service`

**Local Development:**
- **URL**: `http://127.0.0.1:8819/webhooks/freescout`
- **File**: `~/bots/smit/assistant/web/webhooks/freescout/webhooks_freescout.py`

**Supported Events:**
- conversation.created / updated
- thread.created
- customer.created / updated

**Security:**
- HMAC SHA-256 signature validation using webhook secret
- Headers: `X-Hub-Signature-256` or `X-Freescout-Signature`

## Development Notes

- The system uses Russian language for customer interactions
- All customer data flows through multiple systems (amoCRM, FreeScout, GAS)
- Phone numbers are normalized to `+79XXXXXXXXX` format
- Scenario transitions are triggered by conversation context
- The `99/` directory contains experimental and testing code
- Logs are stored in `logs/` directory with rotation
- Runtime data (PIDs) stored in `runtime/` directory

### Webhook Configuration Files

**Production Server (83.166.247.130):**
- **Nginx Config**: `/etc/nginx/sites-available/assistant.smit34.ru`
- **Systemd Service**: `/etc/systemd/system/freescout-webhooks.service`
- **Python App**: `~/bots/smit/assistant/web/webhooks/freescout/webhooks_freescout.py`
- **Environment**: `~/bots/smit/assistant/web/webhooks/freescout/.env`

**Domain Configuration:**
- **A-record**: `assistant.smit34.ru → 83.166.247.130`
- **Nginx proxy**: `assistant.smit34.ru:80/webhooks/freescout → localhost:8819`

**Service Management:**
```bash
# Check service status
systemctl status freescout-webhooks

# Restart service
systemctl restart freescout-webhooks

# View logs
journalctl -u freescout-webhooks -f

# Reload nginx
systemctl reload nginx
```