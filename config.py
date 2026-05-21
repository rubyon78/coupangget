"""환경 설정."""
from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent
DATA_DIR = ROOT / "data"
OUTPUT_DIR = ROOT / "output"
BROWSER_STATE = DATA_DIR / "browser_state.json"

DEFAULT_ORDER_LIST_URL = "https://mc.coupang.com/ssr/desktop/order/list"

load_dotenv(ROOT / ".env")


def get_order_list_url() -> str:
    return os.getenv("ORDER_LIST_URL", DEFAULT_ORDER_LIST_URL).strip()


def get_output_csv() -> Path | None:
    raw = os.getenv("OUTPUT_CSV", "").strip()
    if not raw:
        return None
    p = Path(raw)
    return p if p.is_absolute() else ROOT / p


def get_lookback_days() -> int:
    try:
        return max(1, int(os.getenv("LOOKBACK_DAYS", "90")))
    except ValueError:
        return 90


def headless() -> bool:
    return os.getenv("HEADLESS", "false").strip().lower() in ("1", "true", "yes")
