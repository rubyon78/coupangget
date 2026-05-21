"""API JSON·DOM에서 주문 행 추출."""
from __future__ import annotations

import json
import re
from typing import Any

# CSV 컬럼 (고정)
CSV_FIELDS = (
    "order_id",
    "order_at",
    "status",
    "product_name",
    "option_name",
    "quantity",
    "order_amount",
    "buyer_name",
    "raw_snippet",
)

_ORDER_KEY_HINTS = re.compile(
    r"order.?id|orderid|order.?no|orderno|shipmentboxid|packageid",
    re.I,
)
_PRODUCT_HINTS = re.compile(r"product|item|vendoritem|sellerproduct", re.I)
_STATUS_HINTS = re.compile(r"status|state|delivery", re.I)
_DATE_HINTS = re.compile(r"date|at|time|paid|ordered", re.I)
_AMOUNT_HINTS = re.compile(r"amount|price|total|payment", re.I)
_QTY_HINTS = re.compile(r"qty|quantity|count", re.I)


def _flatten_dict(d: dict[str, Any], prefix: str = "") -> dict[str, Any]:
    out: dict[str, Any] = {}
    for k, v in d.items():
        key = f"{prefix}.{k}" if prefix else str(k)
        if isinstance(v, dict):
            out.update(_flatten_dict(v, key))
        elif isinstance(v, list) and v and isinstance(v[0], dict):
            for i, item in enumerate(v[:3]):
                if isinstance(item, dict):
                    out.update(_flatten_dict(item, f"{key}[{i}]"))
        else:
            out[key] = v
    return out


def _pick(flat: dict[str, Any], pattern: re.Pattern[str]) -> str:
    for k, v in flat.items():
        if pattern.search(k) and v not in (None, "", []):
            return str(v)
    return ""


def _normalize_row(obj: dict[str, Any]) -> dict[str, str] | None:
    flat = _flatten_dict(obj)
    order_id = _pick(flat, _ORDER_KEY_HINTS)
    if not order_id:
        return None
    return {
        "order_id": order_id,
        "order_at": _pick(flat, _DATE_HINTS),
        "status": _pick(flat, _STATUS_HINTS),
        "product_name": _pick(flat, _PRODUCT_HINTS),
        "option_name": "",
        "quantity": _pick(flat, _QTY_HINTS),
        "order_amount": _pick(flat, _AMOUNT_HINTS),
        "buyer_name": "",
        "raw_snippet": json.dumps(obj, ensure_ascii=False)[:500],
    }


def _walk_json(node: Any, rows: list[dict[str, str]], seen_ids: set[str]) -> None:
    if isinstance(node, dict):
        row = _normalize_row(node)
        if row and row["order_id"] not in seen_ids:
            seen_ids.add(row["order_id"])
            rows.append(row)
        for v in node.values():
            _walk_json(v, rows, seen_ids)
    elif isinstance(node, list):
        for item in node:
            _walk_json(item, rows, seen_ids)


def extract_from_api_payload(payload: Any) -> list[dict[str, str]]:
    rows: list[dict[str, str]] = []
    seen: set[str] = set()
    _walk_json(payload, rows, seen)
    return rows


def _looks_like_order_api(url: str) -> bool:
    u = url.lower()
    if any(x in u for x in (".png", ".jpg", ".css", ".js", ".woff", "analytics")):
        return False
    return any(
        k in u
        for k in (
            "order",
            "shipment",
            "delivery",
            "package",
            "rg/",
            "vendor",
            "list",
            "search",
        )
    )


def collect_from_responses(
    responses: list[tuple[str, Any]],
) -> list[dict[str, str]]:
    all_rows: list[dict[str, str]] = []
    seen: set[str] = set()
    for url, payload in responses:
        if not _looks_like_order_api(url):
            continue
        for row in extract_from_api_payload(payload):
            if row["order_id"] in seen:
                continue
            seen.add(row["order_id"])
            all_rows.append(row)
    return all_rows


def extract_from_dom_text(lines: list[str]) -> list[dict[str, str]]:
    """테이블/카드 텍스트 라인에서 최소 정보 추출 (폴백)."""
    rows: list[dict[str, str]] = []
    order_pat = re.compile(r"(?:주문\s*번호|Order\s*#?)\s*[:：]?\s*(\S+)", re.I)
    amount_pat = re.compile(r"([\d,]+)\s*원")
    for i, line in enumerate(lines):
        m = order_pat.search(line)
        if not m:
            continue
        amount = ""
        am = amount_pat.search(line)
        if am:
            amount = am.group(1).replace(",", "")
        product = lines[i + 1].strip() if i + 1 < len(lines) else ""
        rows.append(
            {
                "order_id": m.group(1),
                "order_at": "",
                "status": "",
                "product_name": product[:200],
                "option_name": "",
                "quantity": "",
                "order_amount": amount,
                "buyer_name": "",
                "raw_snippet": line[:300],
            }
        )
    return rows
