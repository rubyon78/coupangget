#!/usr/bin/env python3
"""
쿠팡 판매자센터(mc.coupang.com) 주문목록 → CSV

1) 최초 실행: 브라우저가 열리면 쿠팡 판매자센터에 로그인합니다.
2) 로그인 후 주문목록 페이지가 보이면 터미널에서 Enter.
3) data/browser_state.json 에 세션이 저장되어 다음부터 재사용됩니다.

  pip install -r requirements.txt
  playwright install chromium
  python crawl_orders.py
  python crawl_orders.py --debug   # API URL 로그
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path
from typing import Any

from config import (
    BROWSER_STATE,
    DATA_DIR,
    OUTPUT_DIR,
    get_order_list_url,
    get_output_csv,
    headless,
)
from export_csv import default_output_path, write_orders_csv
from extractors import collect_from_responses, extract_from_dom_text

ORDER_LIST_URL = get_order_list_url()
SCROLL_PAUSE = 1.2
MAX_SCROLL = 25


def _parse_json_body(text: str) -> Any | None:
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        return None


def _wait_for_login(page, *, debug: bool) -> None:
    print(
        "\n[안내] 브라우저에서 쿠팡 판매자센터(mc.coupang.com)에 로그인하세요.\n"
        f"       주문목록이 보이면 이 터미널에서 Enter를 누르세요.\n"
        f"       URL: {ORDER_LIST_URL}\n"
    )
    page.goto(ORDER_LIST_URL, wait_until="domcontentloaded", timeout=120_000)
    input("로그인·주문목록 확인 후 Enter … ")


def _scroll_to_load(page) -> None:
    prev = 0
    for _ in range(MAX_SCROLL):
        page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
        time.sleep(SCROLL_PAUSE)
        height = page.evaluate("document.body.scrollHeight")
        if height == prev:
            break
        prev = height


def _capture_api_responses(page, *, debug: bool) -> list[tuple[str, Any]]:
    captured: list[tuple[str, Any]] = []

    def on_response(response):
        try:
            if response.status != 200:
                return
            ct = (response.headers.get("content-type") or "").lower()
            if "json" not in ct and "javascript" not in ct:
                return
            body = response.text()
            data = _parse_json_body(body)
            if data is None:
                return
            url = response.url
            captured.append((url, data))
            if debug:
                print(f"[api] {response.status} {url[:120]}")
        except Exception:
            pass

    page.on("response", on_response)
    return captured


def run(*, debug: bool = False, login_only: bool = False) -> Path:
    try:
        from playwright.sync_api import sync_playwright
    except ImportError as e:
        raise SystemExit(
            "playwright 가 필요합니다.\n"
            "  pip install -r requirements.txt\n"
            "  playwright install chromium"
        ) from e

    DATA_DIR.mkdir(parents=True, exist_ok=True)
    out_path = get_output_csv() or default_output_path(OUTPUT_DIR)

    with sync_playwright() as p:
        browser = p.chromium.launch(
            headless=headless(),
            args=["--disable-blink-features=AutomationControlled"],
        )
        context_kwargs: dict = {
            "locale": "ko-KR",
            "viewport": {"width": 1440, "height": 900},
            "user_agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/131.0.0.0 Safari/537.36"
            ),
        }
        if BROWSER_STATE.exists():
            context_kwargs["storage_state"] = str(BROWSER_STATE)

        context = browser.new_context(**context_kwargs)
        page = context.new_page()
        captured = _capture_api_responses(page, debug=debug)

        if not BROWSER_STATE.exists() or login_only:
            _wait_for_login(page, debug=debug)
            context.storage_state(path=str(BROWSER_STATE))
            print(f"세션 저장: {BROWSER_STATE}")
            if login_only:
                browser.close()
                return BROWSER_STATE

        print(f"주문목록 로딩: {ORDER_LIST_URL}")
        page.goto(ORDER_LIST_URL, wait_until="networkidle", timeout=120_000)
        time.sleep(3)
        _scroll_to_load(page)
        time.sleep(2)

        rows = collect_from_responses(captured)
        if not rows:
            print("API에서 주문을 찾지 못했습니다. DOM 텍스트로 폴백합니다.")
            body_text = page.locator("body").inner_text()
            lines = [ln.strip() for ln in body_text.splitlines() if ln.strip()]
            rows = extract_from_dom_text(lines)

        if debug and captured:
            debug_file = DATA_DIR / "last_api_urls.txt"
            debug_file.write_text(
                "\n".join(u for u, _ in captured),
                encoding="utf-8",
            )
            print(f"캡처 API {len(captured)}건 → {debug_file}")

        context.storage_state(path=str(BROWSER_STATE))
        browser.close()

    if not rows:
        raise SystemExit(
            "추출된 주문이 없습니다.\n"
            "- 판매자센터에 로그인했는지, 주문목록에 데이터가 있는지 확인하세요.\n"
            "- python crawl_orders.py --login 으로 세션을 다시 저장하세요.\n"
            "- python crawl_orders.py --debug 로 API URL을 확인한 뒤 이슈를 알려주세요."
        )

    path = write_orders_csv(rows, out_path)
    print(f"CSV 저장: {path} ({len(rows)}건)")
    return path


def main() -> None:
    parser = argparse.ArgumentParser(description="쿠팡 판매자센터 주문목록 → CSV")
    parser.add_argument(
        "--login",
        action="store_true",
        help="브라우저만 열어 로그인·세션 저장 (CSV 생략)",
    )
    parser.add_argument("--debug", action="store_true", help="API URL 로그")
    args = parser.parse_args()
    try:
        run(debug=args.debug, login_only=args.login)
    except KeyboardInterrupt:
        print("\n중단됨.")
        sys.exit(130)


if __name__ == "__main__":
    main()
