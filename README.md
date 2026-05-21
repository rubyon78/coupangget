# coupangget

쿠팡 **판매자센터** [주문목록](https://mc.coupang.com/ssr/desktop/order/list) 데이터를 브라우저 자동화로 수집해 CSV로 저장합니다.

> `household-budget`와 별도 프로젝트입니다. 로그인이 필요하므로 API 키 없이 **Playwright + 저장된 세션** 방식을 사용합니다.

## 요구 사항

- Python 3.10+
- 쿠팡 판매자센터(mc.coupang.com) 계정

## 설치

```powershell
cd f:\yoon\coupangget
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
playwright install chromium
```

## 사용법

### 1) 최초 로그인 (세션 저장)

```powershell
python crawl_orders.py --login
```

브라우저가 열리면 **판매자센터에 로그인**한 뒤 주문목록이 보이면 터미널에서 **Enter**합니다.  
`data/browser_state.json`에 쿠키·세션이 저장됩니다.

### 2) 주문 CSV 수집

```powershell
python crawl_orders.py
```

기본 저장 위치: `output/orders_YYYYMMDD_HHMMSS.csv`

### 옵션

| 명령 | 설명 |
|------|------|
| `python crawl_orders.py --debug` | 주문 관련 API URL을 `data/last_api_urls.txt`에 기록 |
| `python crawl_orders.py --login` | 세션만 갱신 |

### 환경 변수 (`.env`)

`.env.example`을 복사해 `.env`를 만듭니다.

```env
ORDER_LIST_URL=https://mc.coupang.com/ssr/desktop/order/list
OUTPUT_CSV=output/orders.csv
HEADLESS=false
LOOKBACK_DAYS=90
```

로그인·세션 확인 후 `HEADLESS=true`로 바꿀 수 있습니다.

## CSV 컬럼

| 컬럼 | 설명 |
|------|------|
| order_id | 주문번호(추정) |
| order_at | 주문·결제 일시 |
| status | 배송/주문 상태 |
| product_name | 상품명 |
| option_name | 옵션 |
| quantity | 수량 |
| order_amount | 금액 |
| buyer_name | 구매자 |
| raw_snippet | 원본 JSON 일부 |

페이지/API 구조가 바뀌면 `extractors.py`의 키 매칭 규칙을 조정할 수 있습니다.

## Cursor Simple Browser

Cursor에서 `https://mc.coupang.com/ssr/desktop/order/list`를 열어 두면 **로그인 확인**에 도움이 됩니다.  
실제 수집은 위 `crawl_orders.py`가 **로컬 Chromium**으로 동일 URL을 열어 처리합니다.

## 공식 Open API (선택)

대량·안정 수집이 필요하면 [Coupang Open API](https://developers.coupangcorp.com/)의 주문 조회 API와 Access/Secret Key 발급을 검토하세요.  
이 프로젝트는 **웹 화면 기준 크롤링**에 맞춰져 있습니다.

## 문제 해결

- **Access denied** → 판매자 계정으로 mc.coupang.com 로그인 여부 확인
- **0건** → `--login`으로 세션 재저장, 목록에 주문이 있는지 확인, `--debug`로 API 캡처 확인
- **404 gemini** 등 → 이 프로젝트와 무관 (`household-budget`)

## 폴더 구조

```
coupangget/
  crawl_orders.py    # 실행 진입점
  config.py
  extractors.py
  export_csv.py
  data/              # browser_state.json (git 제외)
  output/            # CSV 결과
```
