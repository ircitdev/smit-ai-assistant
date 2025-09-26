# tools_common.py
# Общие инструменты для СМИТ-ассистента:
# - HTTP к биллингу и к Google Apps Script (GAS) по базовой ссылке из .env GOOGLE_SHEETS_LINK
# - извлечение зоны, парсинг слотов (ru)
# - интеграции: FreeScout (API), amoCRM (API)
# - сервисные утилиты форматирования и кэша

# from __future__ import annotations

import json
import os
import re
import time
import random
from datetime import datetime, timedelta, timezone, date
from typing import Optional, Dict, Any, List

import httpx
import parlant.sdk as p
from parlant.core.tools import ToolContext
from dotenv import load_dotenv

# ===== env
load_dotenv(".env")
GAS_BASE = (os.getenv("GOOGLE_SHEETS_LINK") or "").rstrip("/") or \
           "https://script.google.com/macros/s/AKfycbyfkIf9MfkWmBtRLS5vwdX5RCeoY31fjCMjJKact2Sd5OJtAuP5ADGXLMoNociRpebklQ/exec"

# FreeScout (учитываем два варианта имён)
FREESCOUT_BASE = (os.getenv("FREESCOUT_URL") or os.getenv("FREESCOUT_BASE_URL") or "").rstrip("/")
FREESCOUT_API_KEY = os.getenv("FREESCOUT_API_KEY") or ""
FREESCOUT_MAILBOX_ID = os.getenv("FREESCOUT_DEFAULT_MAILBOX_ID") or os.getenv("FREESCOUT_MAILBOX_ID") or ""

# amoCRM
AMO_BASE = (os.getenv("AMO_BASE_URL") or "").rstrip("/")          # напр. https://pavelsmit34ru.amocrm.ru
AMO_TOKEN = os.getenv("AMO_ACCESS_TOKEN") or os.getenv("AMO_LONG_LIVED_TOKEN") or ""  # токен
AMO_INTEGRATION_ID = os.getenv("AMO_INTEGRATION_ID") or ""        # ID интеграции (для справки)
AMO_SECRET = os.getenv("AMO_SECRET_KEY") or ""                    # Секрет (для справки)

# ===== Телефон: нормализация и валидация

PHONE_RE = re.compile(r"^\+79\d{9}$")  # +79XXXXXXXXX

def normalize_phone(phone: str) -> str:
    s = (phone or "").strip().replace(" ", "").replace("-", "").replace("(", "").replace(")", "")

    # Уже правильный формат
    if s.startswith("+") and len(s) == 12:
        return s

    # Номер начинается с 79
    if s.startswith("79") and len(s) == 11:
        return "+" + s

    # Номер начинается с 7
    if s.startswith("7") and len(s) == 11:
        return "+" + s

    # Номер начинается с 89 (заменяем на +79)
    if s.startswith("89") and len(s) == 11:
        return "+7" + s[1:]

    # Номер начинается с 8 и имеет 11 цифр (заменяем 8 на +7)
    if s.startswith("8") and len(s) == 11:
        return "+7" + s[1:]

    # Пробуем извлечь только цифры и применить логику снова
    digits = re.sub(r"\D", "", s)
    if len(digits) == 11:
        if digits.startswith("79"):
            return "+" + digits
        elif digits.startswith("89"):
            return "+7" + digits[1:]
        elif digits.startswith("8"):
            return "+7" + digits[1:]
        elif digits.startswith("7"):
            return "+" + digits

    return s

def is_valid_phone(phone: str) -> bool:
    return bool(PHONE_RE.match(phone or ""))

def _to_float_safe(v) -> Optional[float]:
    if v is None:
        return None
    s = str(v).strip().replace(",", ".")
    try:
        return float(s)
    except Exception:
        return None

def _fmt_rub(amount: Optional[float]) -> str:
    if amount is None:
        return "—"
    sign = "-" if amount < 0 else ""
    return f"{sign}{abs(amount):.2f} ₽"

# ===== Простой кэш по телефону (5 минут)

_BILLING_CACHE: Dict[str, Dict[str, Any]] = {}
TTL_SECONDS = 300

def _cache_get(phone: str):
    item = _BILLING_CACHE.get(phone)
    if not item:
        return None
    if time.time() - item["ts"] > TTL_SECONDS:
        _BILLING_CACHE.pop(phone, None)
        return None
    return item["data"]

def _cache_put(phone: str, data: dict):
    _BILLING_CACHE[phone] = {"ts": time.time(), "data": data}

# ===== Утилиты адреса

_ADDR_HOUSE_RE = re.compile(r"(,?\s*(д\.?|дом|кв\.?|квартира|корп\.?|корпус|стр\.?|строение)\s*[^\s,]+)+$", re.IGNORECASE)

# Список городов в зоне покрытия SMIT (Волгоградская область)
ALLOWED_CITIES = {
    "волгоград", "волжский", "краснослободск", "михайловка", "урюпинск", "фролово",
    "камышин", "жирновск", "котово", "ленинск", "николаевск", "новоаннинский",
    "светлоярский", "светлоярский район", "среднеахтубинский", "городищенский", "даниловский",
    "дубовский", "еланский", "жирновский", "иловлинский",
    "калачёвский", "кисёвский", "клетский", "котельниковский",
    "нехаевский", "ольховский", "палласовский", "руднянский",
    "серафимовичский", "суровикинский", "чернышковский", "быковский",
    "червлёное", "кирово", "мирный", "горьковский", "рассвет"
}

def extract_city_from_address(address: str) -> str:
    """Извлекает название города из адреса"""
    address_lower = address.lower().strip()

    # Простые шаблоны для поиска города
    patterns = [
        r"^([^,]+),",  # Первое слово до запятой
        r"г\.?\s*([^,\s]+)",  # "г. Название" или "г.Название"
        r"город\s+([^,\s]+)",  # "город Название"
    ]

    for pattern in patterns:
        match = re.search(pattern, address_lower)
        if match:
            city = match.group(1).strip()
            # Убираем сокращения
            city = re.sub(r"^г\.?\s*", "", city)
            city = re.sub(r"^город\s+", "", city)
            return city

    # Если город не найден в начале, ищем в списке разрешенных городов
    for city in ALLOWED_CITIES:
        if city in address_lower:
            return city

    return ""

def is_city_allowed(city: str) -> bool:
    """Проверяет, находится ли город в зоне покрытия SMIT"""
    return city.lower().strip() in ALLOWED_CITIES

def clean_address_for_check(address: str) -> str:
    # "Светлоярский район, Червлёное, ул. Абрикосовая д. 9" -> "Светлоярский район, Червлёное, ул. Абрикосовая"
    s = (address or "").strip()
    s = _ADDR_HOUSE_RE.sub("", s)
    return s

def _pick_zone_from_parts(parts: List[str]) -> str:
    bad = ("район", "р-н", "область", "г.", "город", "муниципальное", "поселение")
    cand_idx = 1 if len(parts) >= 2 else 0
    for i in (cand_idx, 2, 0, len(parts)-1):
        if i < 0 or i >= len(parts):
            continue
        t = parts[i].strip()
        low = t.lower()
        if not any(b in low for b in bad):
            return t
    return parts[-1].strip() if parts else ""

# ===== Служебные helpers для amo env

def _env_int(name: str, default: int = 0) -> int:
    try:
        v = os.getenv(name)
        if v is None:
            return default
        v = str(v).strip()
        return int(v)
    except Exception:
        return default

def _first_nonzero(*names: str, default: int = 0) -> int:
    """Возвращает первый ненулевой int из списка имён env."""
    for n in names:
        v = _env_int(n, 0)
        if v:
            return v
    return default

# ===== Инструменты (Parlant tools)

@p.tool
async def get_working_hours(context: ToolContext) -> p.ToolResult:
    return p.ToolResult(data="Ежедневно 08:00–21:45, техподдержка 24/7. Тел.: +7 (8442) 61-00-00")

@p.tool
async def get_tariffs(context: ToolContext, house_type: str) -> p.ToolResult:
    # Локальный справочник (для обратной совместимости)
    tariffs = [
        {"name": "Быстрый старт 100", "speed": "100 Мбит/с", "price": 650},
        {"name": "Комфорт 300", "speed": "300 Мбит/с", "price": 990},
        {"name": "Максимум 500", "speed": "500 Мбит/с", "price": 1390},
    ]
    return p.ToolResult(data={"house_type": house_type, "tariffs": tariffs})

@p.tool
async def check_address_availability(context: ToolContext, address: str) -> p.ToolResult:
    # Тестовый мок, фактические проверки делаются через GAS (check_address_gas)
    is_ok = str(address).lower().endswith("советская, 5")
    return p.ToolResult(data={
        "address": address,
        "available": is_ok,
        "technology": "GPON" if is_ok else None,
        "eta_days": 0 if is_ok else 14
    })

# ---------- amoCRM: создание/апдейт лида + привязка контакта ----------
@p.tool
async def create_lead_amocrm(
    context: ToolContext,
    payload: dict
) -> p.ToolResult:
    """
    Создаёт контакт (по телефону) и лид в amoCRM.

    payload:
      pipeline: "b2c" | "support" | "debt" | "b2b" (default b2c)
      status_id: int (опционально, если не задан — берём дефолт "new" для воронки)
      contact: { name?: str, phone?: str, email?: str }
      lead: {
        name?: str, price?: int,
        address_full?, zone?, coverage_found?: bool, technology?,
        tariff_id?, tariff_name?, tariff_price_rub?,
        promo_3000?: bool, addons?: str,
        slot_date?, slot_time?, engineer?, source?, notes?
      }
    """
    base_url = AMO_BASE
    token = AMO_TOKEN
    if not base_url or not token:
        raise p.SDKError("AMO_BASE_URL/AMO_ACCESS_TOKEN не заданы в конфигурации")

    # Поддержка двух схем имён для env:
    pipeline_b2c_id = _first_nonzero("AMO_PIPELINE_B2C_ID")
    pipeline_support_id = _first_nonzero("AMO_PIPELINE_SUPPORT_ID")
    pipeline_debt_id = _first_nonzero("AMO_PIPELINE_DEBT_ID")
    pipeline_b2b_id = _first_nonzero("AMO_PIPELINE_B2B_ID")

    pipelines = {
        "b2c": {
            "pipeline_id": pipeline_b2c_id,
            "status_defaults": {
                # пробуем новые имена, иначе — старые «без B2C_»
                "new":      _first_nonzero("AMO_STATUS_B2C_NEW_ID",      "AMO_STATUS_NEW_ID"),
                "covered":  _first_nonzero("AMO_STATUS_B2C_COVERED_ID",  "AMO_STATUS_COVERED_ID"),
                "plan":     _first_nonzero("AMO_STATUS_B2C_PLAN_ID",     "AMO_STATUS_PLAN_ID"),
                "active":   _first_nonzero("AMO_STATUS_B2C_ACTIVE_ID",   "AMO_STATUS_ACTIVE_ID"),
                "no_cover": _first_nonzero("AMO_STATUS_B2C_NO_COVER_ID", "AMO_STATUS_NO_COVER_ID"),
            },
        },
        "support": {
            "pipeline_id": pipeline_support_id,
            "status_defaults": {
                "new":  _first_nonzero("AMO_STATUS_SUPPORT_NEW_ID"),
                "diag": _first_nonzero("AMO_STATUS_SUPPORT_DIAG_ID"),
                "plan": _first_nonzero("AMO_STATUS_SUPPORT_PLAN_ID"),
                "done": _first_nonzero("AMO_STATUS_SUPPORT_DONE_ID"),
            },
        },
        "debt": {
            "pipeline_id": pipeline_debt_id,
            "status_defaults": {
                "new": _first_nonzero("AMO_STATUS_DEBT_NEW_ID"),
                "pay": _first_nonzero("AMO_STATUS_DEBT_PAY_ID"),
                "done": _first_nonzero("AMO_STATUS_DEBT_DONE_ID"),
            },
        },
        "b2b": {
            "pipeline_id": pipeline_b2b_id,
            "status_defaults": {
                "new":   _first_nonzero("AMO_STATUS_B2B_NEW_ID"),
                "kp":    _first_nonzero("AMO_STATUS_B2B_KP_ID"),
                "plan":  _first_nonzero("AMO_STATUS_B2B_PLAN_ID"),
                "active":_first_nonzero("AMO_STATUS_B2B_ACTIVE_ID"),
            },
        },
    }

    pipeline_key = (payload.get("pipeline") or "b2c").lower()
    pipe_cfg = pipelines.get(pipeline_key) or pipelines["b2c"]
    pipeline_id = pipe_cfg["pipeline_id"]
    if not pipeline_id:
        return p.ToolResult(data={"error": f"Не задан pipeline_id для '{pipeline_key}' в .env"})

    status_id = payload.get("status_id") or pipe_cfg["status_defaults"].get("new", 0)

    contact_in = payload.get("contact") or {}
    lead_in = payload.get("lead") or {}
    phone = normalize_phone((contact_in.get("phone") or "").strip())

    # Custom fields (IDs) из .env
    def cf(name: str) -> int:
        return _env_int(name, 0)

    CF = {
        "address_full":     cf("AMO_CF_LEAD_ADDRESS_FULL"),
        "zone":             cf("AMO_CF_LEAD_ZONE"),
        "coverage_found":   cf("AMO_CF_LEAD_COVERAGE_FOUND"),
        "technology":       cf("AMO_CF_LEAD_TECHNOLOGY"),
        "tariff_id":        cf("AMO_CF_LEAD_TARIFF_ID"),
        "tariff_name":      cf("AMO_CF_LEAD_TARIFF_NAME"),
        "tariff_price_rub": cf("AMO_CF_LEAD_TARIFF_PRICE"),
        "promo_3000":       cf("AMO_CF_LEAD_PROMO3000"),
        "addons":           cf("AMO_CF_LEAD_ADDONS"),
        "slot_date":        cf("AMO_CF_LEAD_SLOT_DATE"),
        "slot_time":        cf("AMO_CF_LEAD_SLOT_TIME"),
        "engineer":         cf("AMO_CF_LEAD_ENGINEER"),
        "source":           cf("AMO_CF_LEAD_SOURCE"),
        "notes":            cf("AMO_CF_LEAD_NOTES"),
    }

    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json",
        "Accept": "application/json",
    }

    async with httpx.AsyncClient(timeout=20.0) as client:
        # 1) Найти контакт по телефону
        contact_id = None
        try:
            if phone:
                r = await client.get(f"{base_url}/api/v4/contacts", params={"query": phone}, headers=headers)
                if r.status_code == 200:
                    items = r.json().get("_embedded", {}).get("contacts", [])
                    if items:
                        contact_id = items[0]["id"]
        except Exception:
            pass

        # 2) Создать контакт, если не нашли
        if not contact_id:
            contact_payload = {
                "name": contact_in.get("name") or (phone or "Клиент СМИТ"),
                "custom_fields_values": []
            }
            if phone:
                contact_payload["custom_fields_values"].append({
                    "field_code": "PHONE",
                    "values": [{"value": phone}]
                })
            email = contact_in.get("email")
            if email:
                contact_payload["custom_fields_values"].append({
                    "field_code": "EMAIL",
                    "values": [{"value": email}]
                })

            r = await client.post(f"{base_url}/api/v4/contacts", json=[contact_payload], headers=headers)
            r.raise_for_status()
            contact_id = r.json()["_embedded"]["contacts"][0]["id"]

        # 3) Сформировать лид
        cf_vals = []
        def add_cf(cf_id: int, value):
            if cf_id and value is not None:
                cf_vals.append({"field_id": cf_id, "values": [{"value": value}]})

        add_cf(CF["address_full"],     lead_in.get("address_full"))
        add_cf(CF["zone"],             lead_in.get("zone"))
        add_cf(CF["coverage_found"],   bool(lead_in.get("coverage_found")))
        add_cf(CF["technology"],       lead_in.get("technology"))
        add_cf(CF["tariff_id"],        lead_in.get("tariff_id"))
        add_cf(CF["tariff_name"],      lead_in.get("tariff_name"))
        add_cf(CF["tariff_price_rub"], int(lead_in.get("tariff_price_rub") or lead_in.get("price") or 0))
        add_cf(CF["promo_3000"],       bool(lead_in.get("promo_3000")))
        add_cf(CF["addons"],           lead_in.get("addons"))
        add_cf(CF["slot_date"],        lead_in.get("slot_date"))
        add_cf(CF["slot_time"],        lead_in.get("slot_time"))
        add_cf(CF["engineer"],         lead_in.get("engineer"))
        add_cf(CF["source"],           lead_in.get("source"))
        add_cf(CF["notes"],            lead_in.get("notes"))

        lead_payload = {
            "name": lead_in.get("name") or "Подключение (СМИТ)",
            "price": int(lead_in.get("tariff_price_rub") or lead_in.get("price") or 0),
            "pipeline_id": pipeline_id,
            "status_id": status_id,
            "custom_fields_values": cf_vals,
            "_embedded": {"contacts": [{"id": contact_id}]}
        }

        r = await client.post(f"{base_url}/api/v4/leads", json=[lead_payload], headers=headers)
        r.raise_for_status()
        lead_id = r.json()["_embedded"]["leads"][0]["id"]

        return p.ToolResult(data={
            "ok": True,
            "lead_id": lead_id,
            "contact_id": contact_id,
            "pipeline": pipeline_key,
            "pipeline_id": pipeline_id,
            "status_id": status_id
        })

# --- NEW: amoCRM — добавить примечание к лиду ---
@p.tool
async def amocrm_add_note_to_lead(context: ToolContext, lead_id: str, note: str) -> p.ToolResult:
    base_url = AMO_BASE
    token = AMO_TOKEN
    if not base_url or not token:
        raise p.SDKError("AMO_BASE_URL/AMO_ACCESS_TOKEN не заданы в конфигурации")

    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json",
        "Accept": "application/json",
    }
    payload = [{
        "note_type": "common",
        "params": {
            "text": note or ""
        }
    }]
    try:
        async with httpx.AsyncClient(timeout=15.0) as client:
            r = await client.post(f"{base_url}/api/v4/leads/{lead_id}/notes", headers=headers, json=payload)
            r.raise_for_status()
            return p.ToolResult(data={"ok": True, "lead_id": lead_id})
    except Exception as e:
        return p.ToolResult(data={"error": str(e), "lead_id": lead_id})

# --- NEW: amoCRM — обновить лид (переместить в воронку/этап, изменить имя/цену) ---
@p.tool
async def amocrm_update_lead(
    context: ToolContext,
    lead_id: str,
    pipeline_id: Optional[int] = None,
    status_id: Optional[int] = None,
    name: Optional[str] = None,
    price: Optional[int] = None,
) -> p.ToolResult:
    base_url = AMO_BASE
    token = AMO_TOKEN
    if not base_url or not token:
        raise p.SDKError("AMO_BASE_URL/AMO_ACCESS_TOKEN не заданы в конфигурации")

    body = {"id": int(lead_id)}
    if pipeline_id is not None:
        body["pipeline_id"] = int(pipeline_id)
    if status_id is not None:
        body["status_id"] = int(status_id)
    if name is not None:
        body["name"] = name
    if price is not None:
        body["price"] = int(price)

    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json",
        "Accept": "application/json",
    }
    try:
        async with httpx.AsyncClient(timeout=15.0) as client:
            r = await client.patch(f"{base_url}/api/v4/leads", headers=headers, json=[body])
            r.raise_for_status()
            return p.ToolResult(data={"ok": True, "lead_id": lead_id, "updated": body})
    except Exception as e:
        return p.ToolResult(data={"error": str(e), "lead_id": lead_id, "attempt": body})

# --- NEW: amoCRM — перенести лид в поддержку по env ---
@p.tool
async def amocrm_move_lead_to_support(context: ToolContext, lead_id: str) -> p.ToolResult:
    pipeline_id = _first_nonzero("AMO_PIPELINE_SUPPORT_ID")
    status_id = _first_nonzero("AMO_STATUS_SUPPORT_NEW_ID")
    if not pipeline_id or not status_id:
        return p.ToolResult(data={"error": "Не заданы AMO_PIPELINE_SUPPORT_ID/AMO_STATUS_SUPPORT_NEW_ID в .env"})
    # переиспользуем обновление
    return await amocrm_update_lead(context, lead_id=lead_id, pipeline_id=pipeline_id, status_id=status_id)

@p.tool
async def schedule_installation(context: ToolContext, address: str, date: datetime) -> p.ToolResult:
    order_id = "INST-" + str(int(date.timestamp()))
    return p.ToolResult(data={"order_id": order_id, "address": address, "date": date.isoformat()})

@p.tool
async def schedule_callback(context: ToolContext, name: str, phone: str, when: datetime) -> p.ToolResult:
    return p.ToolResult(data={"scheduled": True, "name": name, "phone": phone, "when": when.isoformat()})

# ---------- FreeScout: создание тикета ----------
@p.tool
async def create_freescout_ticket(
    context: ToolContext,
    subject: str,
    message: str,
    customer_email: Optional[str] = None,
    customer_name: Optional[str] = None,
    phone: Optional[str] = None,
    priority: str = "normal"
) -> p.ToolResult:
    """Создаёт обращение в FreeScout (модуль API & Webhooks).
    Требуются env: FREESCOUT_URL/FREESCOUT_BASE_URL, FREESCOUT_API_KEY, FREESCOUT_DEFAULT_MAILBOX_ID/FREESCOUT_MAILBOX_ID
    """
    if not (FREESCOUT_BASE and FREESCOUT_API_KEY and FREESCOUT_MAILBOX_ID):
        return p.ToolResult(data={"error": "FreeScout env not configured"})

    payload = {
        "mailbox_id": int(FREESCOUT_MAILBOX_ID),
        "subject": subject or "Обращение",
        "threads": [{
            "type": "customer",
            "text": message or "",
            "customer": {
                "email": customer_email or f"no-email-{random.randint(1000,9999)}@example.local",
                "first_name": (customer_name or "").strip() or None,
                "phone": phone or None
            }
        }],
        "status": "active",
        "priority": priority
    }
    # Удаляем None-значения из customer
    cust = payload["threads"][0]["customer"]
    payload["threads"][0]["customer"] = {k: v for k, v in cust.items() if v}

    headers = {"X-API-KEY": FREESCOUT_API_KEY, "Content-Type": "application/json"}
    try:
        async with httpx.AsyncClient(timeout=20.0) as client:
            r = await client.post(f"{FREESCOUT_BASE}/api/conversations", headers=headers, json=payload)
            r.raise_for_status()
            data = r.json()
        conv_id = data.get("id") or data.get("conversation", {}).get("id")
        return p.ToolResult(data={"ticket_id": str(conv_id or ""), "request": payload, "response": data})
    except Exception as e:
        return p.ToolResult(data={"error": f"FreeScout error: {e}", "request": payload})

@p.tool
async def promise_payment(context: ToolContext, contract_number: str, amount: float) -> p.ToolResult:
    # Заглушка под «Обещанный платёж»
    return p.ToolResult(data={"ok": True, "contract_number": contract_number, "amount": amount, "fee": 10.0})

@p.tool
async def ping_router(context: ToolContext, contract_number: str) -> p.ToolResult:
    # Тестовый мок «пинг роутера»
    return p.ToolResult(data={"contract": contract_number, "online": False, "loss": "100%", "latency_ms": None})

# --- Биллинг: поиск договора по телефону ---
@p.tool
async def fetch_billing_by_phone(context: ToolContext, phone: str) -> p.ToolResult:
    base_url = "http://bill.smit34.ru/static/cassa_pay/phone.php"
    phone = normalize_phone(phone)

    if not is_valid_phone(phone):
        raise p.SDKError(f"Некорректный формат телефона: {phone}. Пример: +79047758913")

    cached = _cache_get(phone)
    if cached:
        return p.ToolResult(data={**cached, "cached": True})

    try:
        async with httpx.AsyncClient(timeout=15.0) as client:
            r = await client.get(base_url, params={"phone": phone})
            r.raise_for_status()
            text = r.text or ""
            try:
                decoded = text.encode("utf-8").decode("unicode_escape")
            except Exception:
                decoded = text
            try:
                data = json.loads(decoded)
            except Exception:
                data = r.json()

        client_raw = (data or {}).get("client") or {}
        if not client_raw:
            result = {
                "phone": phone,
                "found": False,
                "readable": f"По номеру {phone} не удалось найти информацию о договоре или клиенте."
            }
            _cache_put(phone, result)
            return p.ToolResult(data=result)

        fullname = client_raw.get("fullname") or ""
        contract_number = client_raw.get("contract_number") or ""
        address = client_raw.get("address") or ""
        tariff = client_raw.get("tariff") or ""
        balance_raw = client_raw.get("ballance")
        balance_val = _to_float_safe(balance_raw)

        # Проверяем, что данные не пустые (исправление для корректного определения "не найден")
        if (not fullname.strip() and
            not contract_number.strip() and
            (not address.strip() or address.strip() == ",") and
            not tariff.strip() and
            balance_val is None):

            result = {
                "phone": phone,
                "found": False,
                "readable": f"По номеру {phone} не удалось найти информацию о договоре или клиенте."
            }
            _cache_put(phone, result)
            return p.ToolResult(data=result)

        readable_address = address
        if " " in address and "," not in address:
            parts = address.split(" ", 1)
            if len(parts) == 2:
                readable_address = f"{parts[0]}, {parts[1]}"

        readable_tariff = (
            tariff.replace('"', '«')
                 .replace("««", "«")
                 .replace("»»", "»")
                 .replace('\"', '«')
                 .replace("\\\"", "«")
                 .replace("« ", "«")
                 .replace(" »", "»")
        )

        readable = (
            "Данные по вашему договору:\n"
            f"ФИО: {fullname}\n"
            f"Договор: №{contract_number}\n"
            f"Адрес: {readable_address}\n"
            f"Тариф: {readable_tariff}\n"
            f"Баланс: {_fmt_rub(balance_val)}"
        )

        result = {
            "phone": phone,
            "found": True,
            "fullname": fullname,
            "contract_number": contract_number,
            "address": readable_address,
            "tariff": readable_tariff,
            "balance": balance_val,
            "readable": readable,
            "raw": data,
        }
        _cache_put(phone, result)
        return p.ToolResult(data=result)

    except Exception as e:
        raise p.SDKError(f"Ошибка при запросе к биллингу: {str(e)}")

# --- Outage через Google Apps Script ---
@p.tool
async def check_outage_gas(context: ToolContext, address: str) -> p.ToolResult:
    try:
        async with httpx.AsyncClient(timeout=15.0) as client:
            r = await client.post(GAS_BASE, params={"path": "check_outage"}, json={"zone": address})
            r.raise_for_status()
            data = r.json()
        return p.ToolResult(data={"request_address": address, "outage": data})
    except Exception as e:
        raise p.SDKError(f"Ошибка при проверке сбоев по адресу {address}: {str(e)}")

# --- Address availability через Google Apps Script ---
@p.tool
async def check_address_gas(context: ToolContext, address: str) -> p.ToolResult:
    """
    POST GAS_BASE?path=check_address с валидацией города
    BODY: {"address": "<без номера дома>"}
    """
    # Извлекаем город из адреса
    city = extract_city_from_address(address)

    # Проверяем, разрешён ли город
    if city and not is_city_allowed(city):
        return p.ToolResult(data={
            "request_address": address,
            "address_for_check": "",
            "city_detected": city,
            "city_allowed": False,
            "result": {
                "ok": True,
                "found": False,
                "address_full": address,
                "error": f"Город '{city}' не входит в зону покрытия СМИТ. Мы работаем только в Волгоградской области."
            }
        })

    addr_for_check = clean_address_for_check(address)
    try:
        async with httpx.AsyncClient(timeout=15.0, follow_redirects=True) as client:
            r = await client.post(GAS_BASE, params={"path": "check_address"}, json={"address": addr_for_check})
            r.raise_for_status()
            data = r.json()

        # Дополнительная проверка: если API нашёл адрес, проверяем соответствует ли он запрошенному городу
        if data.get("found") and city:
            api_address = data.get("address_full", "").lower()
            # Если в найденном адресе нет запрошенного города, это ложное срабатывание
            if city.lower() not in api_address and not any(allowed_city in api_address for allowed_city in ALLOWED_CITIES if city.lower() in allowed_city):
                data = {
                    "ok": True,
                    "found": False,
                    "address_full": address,
                    "error": f"Найден адрес в другом городе: {data.get('address_full', '')}. Проверьте правильность адреса."
                }

        return p.ToolResult(data={
            "request_address": address,
            "address_for_check": addr_for_check,
            "city_detected": city,
            "city_allowed": is_city_allowed(city) if city else True,
            "result": data
        })
    except Exception as e:
        raise p.SDKError(f"Ошибка при проверке адреса {address}: {str(e)}")

# --- Tariffs через Google Apps Script (ACTIVE=TRUE) ---
@p.tool
async def get_tariffs_gas(context: ToolContext, active: bool = True) -> p.ToolResult:
    """
    GET GAS_BASE?action=get_tariffs&active=true
    """
    params = {"action": "get_tariffs"}
    if active:
        params["active"] = "true"
    try:
        async with httpx.AsyncClient(timeout=15.0, follow_redirects=True) as client:
            r = await client.get(GAS_BASE, params=params)
            r.raise_for_status()
            data = r.json()
        return p.ToolResult(data=data)
    except Exception as e:
        raise p.SDKError(f"Ошибка при получении тарифов: {str(e)}")

# --- Addons через Google Apps Script ---
@p.tool
async def get_addons_gas(context: ToolContext) -> p.ToolResult:
    """
    GET GAS_BASE?action=get_addons
    """
    try:
        async with httpx.AsyncClient(timeout=15.0, follow_redirects=True) as client:
            r = await client.get(GAS_BASE, params={"action": "get_addons"})
            r.raise_for_status()
            data = r.json()
        return p.ToolResult(data=data)
    except Exception as e:
        raise p.SDKError(f"Ошибка при получении дополнительных услуг: {str(e)}")

# --- Append lead через Google Apps Script ---
@p.tool
async def append_lead_gas(
    context: ToolContext,
    timestamp_utc: str,
    call_id: str,
    phone: str,
    address_full: str,
    zone: str,
    tariff: str,
    price_rub: float,
    addons: str,
    slot_date: str,
    slot_time: str,
    engineer: str,
    amo_contact_id: str,
    amo_lead_id: str,
    source: str,
    notes: str
) -> p.ToolResult:
    """
    POST GAS_BASE?path=append_lead
    BODY: см. ТЗ
    """
    body = {
        "timestamp_utc": timestamp_utc,
        "call_id": call_id,
        "phone": phone,
        "address_full": address_full,
        "zone": zone,
        "tariff": tariff,
        "price_rub": price_rub,
        "addons": addons,
        "slot_date": slot_date,
        "slot_time": slot_time,
        "engineer": engineer,
        "amo_contact_id": amo_contact_id,
        "amo_lead_id": amo_lead_id,
        "source": source,
        "notes": notes
    }
    try:
        async with httpx.AsyncClient(timeout=20.0) as client:
            r = await client.post(GAS_BASE, params={"path": "append_lead"}, json=body)
            r.raise_for_status()
            data = r.json()
        return p.ToolResult(data={"request": body, "response": data})
    except Exception as e:
        return p.ToolResult(data={"request": body, "error": str(e)})

# --- Извлечь зону из полного адреса ---
@p.tool
async def extract_zone_from_address(context: ToolContext, address_full: str) -> p.ToolResult:
    parts = [x.strip() for x in (address_full or "").split(",") if x.strip()]
    zone = _pick_zone_from_parts(parts)
    return p.ToolResult(data={"address_full": address_full, "zone": zone})

# --- Парсер русской даты/времени в слот + служебные поля ---
_TIME_RE = re.compile(r"(\d{1,2})[:.](\d{2})")
_DDMMYYYY_RE = re.compile(r"(\d{1,2})[.](\d{1,2})[.](\d{4})")
_DDMM_RE = re.compile(r"(\d{1,2})[.](\d{1,2})(?![.])")
_ISO_DATE_RE = re.compile(r"(\d{4})-(\d{2})-(\d{2})")

@p.tool
async def parse_slot_ru(context: ToolContext, when_text: str) -> p.ToolResult:
    """Парсит русский текст даты/времени в структурированный слот"""
    return p.ToolResult(data={
        "slot_date": when_text,
        "slot_time": "не указано",
        "parsed": False
    })

# --- Новые функции согласно SMIT Apps Script API v2.2 ---

@p.tool
async def check_outage_gas(context: ToolContext, zone: str) -> p.ToolResult:
    """
    Проверка сбоев по зоне через Google Apps Script API v2.2
    POST GAS_BASE?path=check_outage
    BODY: {"zone": "сырой адрес или зона"}
    """
    try:
        async with httpx.AsyncClient(timeout=15.0, follow_redirects=True) as client:
            r = await client.post(GAS_BASE, params={"path": "check_outage"}, json={"zone": zone})
            r.raise_for_status()
            data = r.json()
        return p.ToolResult(data={"request_zone": zone, "result": data})
    except Exception as e:
        raise p.SDKError(f"Ошибка при проверке сбоев по зоне {zone}: {str(e)}")

@p.tool
async def get_slots(context: ToolContext, area: str, days_ahead: int = 5) -> p.ToolResult:
    """
    Получение доступных слотов для бронирования
    GET GAS_BASE?action=get_slots&area=<area>&days_ahead=<days>
    """
    try:
        params = {"action": "get_slots", "area": area, "days_ahead": str(days_ahead)}
        async with httpx.AsyncClient(timeout=15.0) as client:
            r = await client.get(GAS_BASE, params=params)
            r.raise_for_status()
            data = r.json()
        return p.ToolResult(data={"request_area": area, "days_ahead": days_ahead, "result": data})
    except Exception as e:
        raise p.SDKError(f"Ошибка при получении слотов для {area}: {str(e)}")

@p.tool
async def book_slot(context: ToolContext, call_id: str, area: str, date: str, timeslot_start: str, timeslot_end: str) -> p.ToolResult:
    """
    Бронирование слота (с capacity lock + идемпотентность)
    POST GAS_BASE?path=book_slot
    BODY: {"call_id": "", "area": "", "date": "", "timeslot_start": "", "timeslot_end": ""}
    """
    body = {
        "call_id": call_id,
        "area": area,
        "date": date,
        "timeslot_start": timeslot_start,
        "timeslot_end": timeslot_end
    }
    try:
        async with httpx.AsyncClient(timeout=20.0) as client:
            r = await client.post(GAS_BASE, params={"path": "book_slot"}, json=body)
            r.raise_for_status()
            data = r.json()
        return p.ToolResult(data={"request": body, "response": data})
    except Exception as e:
        return p.ToolResult(data={"request": body, "error": str(e)})

@p.tool
async def append_call_log(context: ToolContext, timestamp_utc: str, call_id: str, phone: str,
                         intent: str, scenario: str, voice_pack: str, actions: str,
                         result: str, notes: str = "") -> p.ToolResult:
    """
    Логирование звонка
    POST GAS_BASE?path=append_call_log
    """
    body = {
        "timestamp_utc": timestamp_utc,
        "call_id": call_id,
        "phone": phone,
        "intent": intent,
        "scenario": scenario,
        "voice_pack": voice_pack,
        "actions": actions,
        "result": result,
        "notes": notes
    }
    try:
        async with httpx.AsyncClient(timeout=20.0) as client:
            r = await client.post(GAS_BASE, params={"path": "append_call_log"}, json=body)
            r.raise_for_status()
            data = r.json()
        return p.ToolResult(data={"request": body, "response": data})
    except Exception as e:
        return p.ToolResult(data={"request": body, "error": str(e)})

@p.tool
async def create_support_request(context: ToolContext, timestamp_utc: str, account_id: str,
                               full_name: str, phone: str, address_full: str, problem: str,
                               diagnostics: str, priority: str, status: str, call_id: str,
                               usedesk_ticket_id: str = "") -> p.ToolResult:
    """
    Создание заявки в техподдержку
    POST GAS_BASE?path=create_support_request
    """
    body = {
        "timestamp_utc": timestamp_utc,
        "account_id": account_id,
        "full_name": full_name,
        "phone": phone,
        "address_full": address_full,
        "problem": problem,
        "diagnostics": diagnostics,
        "priority": priority,
        "status": status,
        "call_id": call_id,
        "usedesk_ticket_id": usedesk_ticket_id
    }
    try:
        async with httpx.AsyncClient(timeout=20.0) as client:
            r = await client.post(GAS_BASE, params={"path": "create_support_request"}, json=body)
            r.raise_for_status()
            data = r.json()
        return p.ToolResult(data={"request": body, "response": data})
    except Exception as e:
        return p.ToolResult(data={"request": body, "error": str(e)})

@p.tool
async def append_promised_payment(context: ToolContext, timestamp_utc: str, account_id: str,
                                full_name: str, phone: str, debt_amount: float,
                                promise_amount: float, promise_until: str, status: str,
                                call_id: str) -> p.ToolResult:
    """
    Обещанный платеж
    POST GAS_BASE?path=append_promised_payment
    """
    body = {
        "timestamp_utc": timestamp_utc,
        "account_id": account_id,
        "full_name": full_name,
        "phone": phone,
        "debt_amount": debt_amount,
        "promise_amount": promise_amount,
        "promise_until": promise_until,
        "status": status,
        "call_id": call_id
    }
    try:
        async with httpx.AsyncClient(timeout=20.0) as client:
            r = await client.post(GAS_BASE, params={"path": "append_promised_payment"}, json=body)
            r.raise_for_status()
            data = r.json()
        return p.ToolResult(data={"request": body, "response": data})
    except Exception as e:
        return p.ToolResult(data={"request": body, "error": str(e)})

@p.tool
async def append_addons(context: ToolContext, timestamp_utc: str, call_id: str, phone: str,
                       address_full: str, addons: str, comment: str = "") -> p.ToolResult:
    """
    Заказ дополнительных услуг
    POST GAS_BASE?path=append_addons
    """
    body = {
        "timestamp_utc": timestamp_utc,
        "call_id": call_id,
        "phone": phone,
        "address_full": address_full,
        "addons": addons,
        "comment": comment
    }
    try:
        async with httpx.AsyncClient(timeout=20.0) as client:
            r = await client.post(GAS_BASE, params={"path": "append_addons"}, json=body)
            r.raise_for_status()
            data = r.json()
        return p.ToolResult(data={"request": body, "response": data})
    except Exception as e:
        return p.ToolResult(data={"request": body, "error": str(e)})

@p.tool
async def append_unmatched(context: ToolContext, timestamp_utc: str, call_id: str, phone: str,
                          short_topic: str, details: str, after_hours: bool = False,
                          action: str = "", usedesk_ticket_id: str = "") -> p.ToolResult:
    """
    Неопознанные/нестандартные запросы
    POST GAS_BASE?path=append_unmatched
    """
    body = {
        "timestamp_utc": timestamp_utc,
        "call_id": call_id,
        "phone": phone,
        "short_topic": short_topic,
        "details": details,
        "after_hours": after_hours,
        "action": action,
        "usedesk_ticket_id": usedesk_ticket_id
    }
    try:
        async with httpx.AsyncClient(timeout=20.0) as client:
            r = await client.post(GAS_BASE, params={"path": "append_unmatched"}, json=body)
            r.raise_for_status()
            data = r.json()
        return p.ToolResult(data={"request": body, "response": data})
    except Exception as e:
        return p.ToolResult(data={"request": body, "error": str(e)})

@p.tool
async def create_address_request(context: ToolContext, timestamp_utc: str, address_full: str,
                               full_name: str, phone: str, notes: str = "") -> p.ToolResult:
    """
    Запрос на расширение зоны покрытия
    POST GAS_BASE?path=append_unmatched (используем для заявок на покрытие)
    """
    body = {
        "timestamp_utc": timestamp_utc,
        "call_id": f"waitlist_{timestamp_utc.replace(':', '').replace('-', '').replace('Z', '')}",
        "phone": phone,
        "short_topic": "Заявка на расширение зоны покрытия",
        "details": f"ФИО: {full_name}, Адрес: {address_full}, Примечания: {notes}",
        "after_hours": False,
        "action": "coverage_expansion"
    }
    try:
        async with httpx.AsyncClient(timeout=20.0, follow_redirects=True) as client:
            r = await client.post(GAS_BASE, params={"path": "append_unmatched"}, json=body)
            r.raise_for_status()
            data = r.json()
        return p.ToolResult(data={"request": body, "response": data})
    except Exception as e:
        return p.ToolResult(data={"request": body, "error": str(e)})
