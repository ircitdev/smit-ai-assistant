# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

This is a Python-based conversational AI assistant for SMIT (СМИТ), an internet service provider. The assistant is built using the Parlant SDK framework and handles customer interactions including billing inquiries, technical support, new client onboarding, and debt collection scenarios.

## Environment Setup

### Python Environment
- Python 3.13.6 is used
- Virtual environment is located in `venv/` directory
- Activate with: `venv\Scripts\activate` (Windows) or `source venv/bin/activate` (Unix-like)
- Dependencies are managed via pip (no requirements.txt file present)

### Environment Variables
Required environment variables in `.env` file:
- `OPENAI_API_KEY`: OpenAI API key for LLM functionality
- `GOOGLE_SHEETS_LINK`: Google Apps Script URL for data operations
- `PARLANT_MODE`: Set to "embedded" or "remote" (controls Parlant server mode)
- `PARLANT_BASE_URL`: Base URL for remote Parlant server (default: http://127.0.0.1:8800)
- `PARLANT_TOOLS_HOST`: Host for tools plugin server (default: 127.0.0.1)
- `PARLANT_TOOLS_PORT`: Port for tools plugin server (default: 8820)

#### Webhook Server Configuration
- `WEBHOOK_HOST`: Host for webhook server (default: 0.0.0.0)
- `WEBHOOK_PORT`: Port for webhook server (default: 8819)

#### FreeScout Integration
- `FREESCOUT_URL`: FreeScout base URL
- `FREESCOUT_API_KEY`: API key for FreeScout integration
- `FREESCOUT_DEFAULT_MAILBOX_ID`: Default mailbox ID for tickets
- `FREESCOUT_WEBHOOK_SECRET`: Secret for webhook signature verification

#### AmoCRM Integration
- `AMO_BASE_URL`: AmoCRM base URL
- `AMO_ACCESS_TOKEN`: Access token for AmoCRM API
- `AMO_INTEGRATION_ID`: Integration ID for AmoCRM
- Multiple pipeline and status IDs for B2C, B2B, Support, and Debt workflows
- Custom field IDs for lead data (address, zone, coverage, tariffs, etc.)

## Running the Application

### Development Commands

#### Start the Assistant (Embedded Mode)
```bash
python smit_assistant.py
```
This is the main entry point that:
- Loads environment variables
- Configures Parlant SDK (embedded or remote mode)
- Creates/retrieves the SMITAI agent
- Registers all scenarios and tools
- Keeps the process running for interaction

#### Start Parlant Server (Remote Mode)
```bash
python start_parlant_server.py
```
Starts the full Parlant server with web interface on port 8800.

#### Web UI Server
```bash
python run_parlant_web.py [--local|--public] [--host HOST] [--port PORT]
```
- `--local`: Bind to 127.0.0.1 (local access only, default)
- `--public`: Bind to 0.0.0.0 (accessible from network)
- Default port: 8800

#### Chat Interface
```bash
cd chat/
npm install  # Install dependencies first time
npm start    # Start HTTP server on port 3000
```
Alternative methods:
```bash
npm run dev    # Same as start but without opening browser
npm run serve  # Use Python HTTP server instead
```
The chat interface uses the parlant-chat-react package and serves an HTML page that connects to the Parlant server.

#### Webhook Server
```bash
python -m uvicorn webhooks_freescout:app --host 0.0.0.0 --port 8819
```
Starts FreeScout webhook receiver (configured via WEBHOOK_HOST/WEBHOOK_PORT).

### Testing

#### Install Test Dependencies
```bash
pip install -r test_requirements.txt
```

#### Run All Tests
```bash
python run_tests.py
# or
pytest tests/
```

#### Run Specific Test Types
```bash
python run_tests.py --unit           # Only unit tests
python run_tests.py --integration    # Only integration tests
python run_tests.py --coverage       # With coverage report
python run_tests.py --verbose        # Verbose output
pytest -m unit                       # Tests marked as unit
pytest -m integration               # Tests marked as integration
pytest -m api                       # Tests marked as api
```

#### Test Structure
- `tests/unit/` - Unit tests for individual functions and modules
- `tests/integration/` - Integration tests for API interactions and full scenarios
- `tests/fixtures/` - Test data and sample responses
- `tests/conftest.py` - Shared test configuration and fixtures
- `.env.test` - Test environment variables

## Architecture

### Core Components

#### Main Application (`smit_assistant.py`)
- Entry point and agent lifecycle management
- Handles both embedded and remote Parlant server modes
- Agent creation and configuration
- Environment validation and setup

#### Scenario System
Conversational flows are organized into separate scenario modules:
- `scenario_entry.py` - Initial phone number validation and billing lookup
- `scenario_new_client.py` - New client onboarding, address checking, tariff selection
- `scenario_support.py` - Technical support interactions
- `scenario_debt.py` - Debt collection and payment handling
- `scenario_blocked_promise.py` - Service blocking and payment promise scenarios

Each scenario module exports a `register_*()` function that adds guidelines to the agent.

#### Tools System (`tools_common.py`)
Contains 19 @p.tool decorated functions for external integrations:
- Billing system integration (`fetch_billing_by_phone`)
- Address and coverage checking (`check_address_gas`, `check_address_availability`)
- Tariff management (`get_tariffs_gas`, `rank_tariffs`)
- CRM integrations (`create_lead_amocrm`, `append_lead_gas`)
- Support ticketing (`create_usedesk_ticket`)
- Payment processing (`promise_payment`)
- Network diagnostics (`ping_router`)

#### Data Persistence
Parlant framework stores data in `parlant-data/` directory:
- Agent configurations
- Conversation sessions
- Guidelines and tools associations
- Embeddings cache

#### Additional Components
- `webhooks_freescout.py` - FastAPI application for FreeScout webhook integration
- `healthcare.py` - Additional healthcare-related functionality  
- `main.py` - Alternative entry point
- `test_web.py` - Web testing utilities
- `dump_amo_stages.py` - Utility for dumping AmoCRM pipeline stages

### Key Design Patterns

#### Scenario Registration
Each scenario uses Parlant's guideline system:
```python
await agent.create_guideline(
    condition="trigger condition description",
    action="what the agent should do",
    tools=[list_of_tools]  # optional
)
```

#### Tool Integration
Tools are registered automatically via `@p.tool` decorator and imported in main module.

#### Phone Number Handling
Standardized phone format: `+79XXXXXXXXX` with validation utilities in `tools_common.py`.

## Development Workflow

### Code Organization
- Keep scenario logic in separate `scenario_*.py` files
- Add new tools as decorated functions in `tools_common.py`
- Import new tools in `smit_assistant.py`
- Register new scenarios in `wire_scenarios()` function

### Testing the Assistant
- Start with `python smit_assistant.py`
- Use Parlant's web UI or chat interface for testing
- Monitor logs in console output
- Check `parlant-data/parlant.log` for detailed logs

### Configuration Changes
- Modify `.env` for environment-specific settings
- Agent name is defined as `AGENT_NAME = "SMITAI"` in `smit_assistant.py`
- Guidelines can be added/modified by updating scenario files

## External Dependencies

### APIs and Services
- OpenAI API (via OPENAI_API_KEY)
- Google Apps Script (GOOGLE_SHEETS_LINK)
- AmoCRM integration
- Usedesk ticketing system
- Internal billing system

### Framework
- Parlant SDK for conversational AI agent framework
- httpx for HTTP requests
- python-dotenv for environment management

## Important Notes

### Security
- API keys and sensitive data are stored in `.env` file (not committed)
- Phone number validation prevents malformed input
- All external API calls include error handling

### Multilingual
- Primary language: Russian
- All user-facing messages, guidelines, and responses are in Russian
- Code comments and variable names mix Russian and English

### Agent Persistence
- Agent configuration persists across restarts
- Existing agents are reused by name ("SMITAI")
- Guidelines are re-registered on each startup (idempotent)