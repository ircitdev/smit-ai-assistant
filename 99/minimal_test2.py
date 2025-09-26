#!/usr/bin/env python3

# Копируем точно такие же импорты
# from __future__ import annotations

import json
import os
import re
import time
import random
from datetime import datetime, timedelta, timezone, date
from typing import Optional, Dict, Any, List

# import httpx
import parlant.sdk as p
from parlant.core.tools import ToolContext
# from dotenv import load_dotenv

# ===== env
# load_dotenv(".env")

# ===== Инструменты (Parlant tools)

@p.tool
async def get_working_hours(context: ToolContext) -> p.ToolResult:
    return p.ToolResult(data="Ежедневно 08:00–21:45, техподдержка 24/7. Тел.: +7 (8442) 61-00-00")

if __name__ == "__main__":
    print("Test passed")