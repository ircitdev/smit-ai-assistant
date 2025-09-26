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
```

### Testing
```bash
# Run tests (if available)
python -m pytest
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
- `PARLANT_BASE_URL` - Parlant server endpoint
- `FREESCOUT_*` - FreeScout integration
- `AMO_*` - amoCRM integration settings
- `GOOGLE_SHEETS_LINK` - Google Apps Script endpoint

## Development Notes

- The system uses Russian language for customer interactions
- All customer data flows through multiple systems (amoCRM, FreeScout, GAS)
- Phone numbers are normalized to `+79XXXXXXXXX` format
- Scenario transitions are triggered by conversation context
- The `99/` directory contains experimental and testing code
- Logs are stored in `logs/` directory with rotation
- Runtime data (PIDs) stored in `runtime/` directory