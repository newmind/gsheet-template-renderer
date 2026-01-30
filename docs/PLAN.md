# Google Sheets Template Renderer - 구현 계획서

> **목표**: `xlsx-template-renderer`와 동일한 Jinja2 스타일 템플릿 문법을 Google Sheets에서 지원하는 라이브러리 개발

## 1. 프로젝트 개요

### xlsx-template-renderer vs gsheet-template-renderer

| 구분 | xlsx-template-renderer | gsheet-template-renderer |
|------|------------------------|--------------------------|
| 데이터 소스 | 로컬 .xlsx 파일 | Google Sheets API |
| 스타일 모델 | openpyxl (Font, Fill, Border 등) | Sheets API CellFormat |
| Rich Text | CellRichText, TextBlock | TextFormatRun |
| 병합 셀 | MergedCellRange | mergeCells API |
| 성능 | 로컬 파일 I/O | API 호출 (Rate Limit) |
| 인증 | 불필요 | OAuth2 / Service Account |

---

## 2. 아키텍처 설계

### 디렉토리 구조

```
gsheet-template-renderer/
├── src/gsheet_template_renderer/
│   ├── __init__.py           # Public API
│   ├── renderer.py           # 메인 렌더링 로직 (신규)
│   ├── sheet_client.py       # Google Sheets API 래퍼 (신규)
│   ├── rich_text.py          # Rich Text 처리 (신규 - 핵심)
│   ├── batch_builder.py      # 배치 요청 빌더 (신규)
│   ├── parser.py             # 재사용 (xlsx-template-renderer)
│   ├── expressions.py        # 재사용
│   ├── filters.py            # 재사용
│   └── exceptions.py         # 확장 (API 에러 추가)
├── tests/
├── docs/
└── pyproject.toml
```

### 모듈 역할

| 모듈 | 상태 | 설명 |
|------|------|------|
| `parser.py` | ✅ 재사용 | 템플릿 문법 파싱 (TokenType, Token, parse_cell 등) |
| `expressions.py` | ✅ 재사용 | 표현식 평가 (ExpressionEvaluator, resolve_path) |
| `filters.py` | ✅ 재사용 | 필터 함수들 (default, length, join 등) |
| `exceptions.py` | ✅ 완료 | 예외 클래스 (API 에러 추가) |
| `sheet_client.py` | 🔲 구현 필요 | Google Sheets API 통신 |
| `renderer.py` | 🔲 구현 필요 | 시트 렌더링 로직 |
| `rich_text.py` | 🔲 구현 필요 | Rich Text 처리 |
| `batch_builder.py` | 🔲 구현 필요 | 배치 요청 빌더 |

---

## 3. Google Sheets API 주요 사항

### 3.1 Rate Limit

| 구분 | 프로젝트당 | 사용자당 |
|------|-----------|---------|
| 읽기 | 300/분 | 60/분 |
| 쓰기 | 300/분 | 60/분 |

**대응 전략**: 
- `BackOffHTTPClient` 사용 (자동 재시도)
- 배치 API 적극 활용 (단일 API 호출로 다수 작업)

### 3.2 Rich Text (textFormatRuns)

**중요**: gspread 자체는 Rich Text 미지원. `gspread-formatting` 패키지 필수.

```python
# Google Sheets API Rich Text 구조
{
    "content": "Hello World",
    "textFormatRuns": [
        {"startIndex": 0, "format": {"bold": True}},
        {"startIndex": 6, "format": {"italic": True}}
    ]
}
```

**주의사항**: 셀 값 업데이트 시 Rich Text 서식이 **삭제됨**. 값 변경 후 반드시 서식 재적용 필요.

### 3.3 스타일 (CellFormat)

```python
cell_format = {
    "textFormat": {"bold": True, "fontSize": 12, "foregroundColor": {...}},
    "backgroundColor": {...},
    "borders": {...},
    "horizontalAlignment": "CENTER",
    "numberFormat": {"type": "NUMBER", "pattern": "#,##0"}
}
```

### 3.4 병합 셀

```python
{
    "mergeCells": {
        "range": {
            "sheetId": 0,
            "startRowIndex": 0,
            "endRowIndex": 2,
            "startColumnIndex": 0,
            "endColumnIndex": 1
        },
        "mergeType": "MERGE_ALL"
    }
}
```

---

## 4. 핵심 컴포넌트 설계

### 4.1 SheetClient

```python
from gspread import BackOffHTTPClient

class SheetClient:
    """Google Sheets API 래퍼"""
    
    @classmethod
    def from_service_account(cls, credentials_path: str) -> "SheetClient":
        """Service Account 인증"""
        
    @classmethod
    def from_oauth(cls, token_path: str) -> "SheetClient":
        """OAuth2 인증"""
    
    def get_sheet_with_formatting(
        self, 
        spreadsheet_id: str, 
        sheet_name: str
    ) -> SheetData:
        """셀 값 + 서식 + Rich Text + 병합 정보 로드"""
        
    def batch_update(self, spreadsheet_id: str, requests: List[dict]):
        """배치 업데이트 실행"""
```

### 4.2 BatchBuilder

```python
class BatchBuilder:
    """Google Sheets batchUpdate 요청 빌더"""
    
    def add_values(self, range: str, values: List[List[Any]]):
        """값 업데이트 추가"""
        
    def add_format(self, range: str, cell_format: dict):
        """서식 적용 추가"""
        
    def add_rich_text(self, row: int, col: int, text: str, runs: List[dict]):
        """Rich Text 적용 추가"""
        
    def add_merge(self, start_row: int, end_row: int, start_col: int, end_col: int):
        """병합 추가"""
        
    def execute(self, spreadsheet) -> None:
        """배치 실행 (단일 API 호출)"""
```

### 4.3 RichTextProcessor

```python
class RichTextProcessor:
    """Rich Text 변수 치환 처리"""
    
    def process(
        self, 
        content: str,
        runs: List[dict],
        context: Dict[str, Any]
    ) -> Tuple[str, List[dict]]:
        """
        Rich Text에서 변수 치환 후 서식 인덱스 재계산
        
        예: "Hello {{ name }}!" + runs
        -> "Hello World!" + 조정된 runs
        """
```

### 4.4 Renderer

```python
def render_template(
    client: SheetClient,
    spreadsheet_id: str,
    data: Dict[str, Any],
    sheets: Optional[List[str]] = None,
    output_spreadsheet_id: Optional[str] = None
) -> None:
    """
    Google Sheets 템플릿 렌더링
    
    Args:
        client: SheetClient 인스턴스
        spreadsheet_id: 템플릿 스프레드시트 ID
        data: 렌더링 데이터
        sheets: 처리할 시트 목록 (None이면 전체)
        output_spreadsheet_id: 출력 스프레드시트 ID (None이면 in-place)
    """
```

---

## 5. 렌더링 플로우

```
1. get_sheet_with_formatting()
   └─ 값, 서식, Rich Text, 병합 정보 한번에 로드 (1 API call)

2. _process_rows() [xlsx-template-renderer 로직 재사용]
   └─ parser.py, expressions.py 사용
   └─ Rich Text 셀: RichTextProcessor로 처리

3. BatchBuilder로 변경사항 수집
   ├─ 값 업데이트
   ├─ 서식 적용
   ├─ Rich Text 재적용 (중요!)
   └─ 병합 재생성

4. batch_update() 실행 (1 API call)

총 API 호출: 2회 (읽기 1 + 쓰기 1)
```

---

## 6. 구현 단계

### Phase 1: 기반 + 기본 렌더링 (1주)
- [x] 프로젝트 구조 설정
- [x] parser.py, expressions.py, filters.py 복사
- [ ] SheetClient 구현 (BackOffHTTPClient 사용)
- [ ] BatchBuilder 기본 구현
- [ ] 기본 변수 치환 (Rich Text 없이)

### Phase 2: Rich Text + 스타일 (1주)
- [ ] RichTextProcessor 구현
- [ ] gspread-formatting 연동
- [ ] 스타일 복사/적용 로직
- [ ] Rich Text 인덱스 재계산 알고리즘

### Phase 3: 제어문 + 병합 (1주)
- [ ] for/if/set 처리
- [ ] 병합 셀 복제 로직
- [ ] 행 삽입/삭제 시 병합 재계산

### Phase 4: 최적화 + 완성 (1주)
- [ ] Rate Limit 핸들링
- [ ] CLI 도구
- [ ] 에러 처리
- [ ] 테스트 및 문서화

---

## 7. API 설계

### 기본 사용법

```python
from gsheet_template_renderer import render_template, SheetClient

# Service Account 인증
client = SheetClient.from_service_account('credentials.json')

# 또는 OAuth2
client = SheetClient.from_oauth('token.json')

# 데이터 준비
data = {
    "title": "월간 리포트",
    "items": [
        {"name": "상품A", "price": 1000},
        {"name": "상품B", "price": 2000},
    ],
    "total": 3000
}

# In-place 렌더링
render_template(
    client=client,
    spreadsheet_id="1BxiMVs0XRA5nFMdKvBdBZjgmUUqptlbs74OgvE2upms",
    data=data
)

# 새 스프레드시트로 출력
render_template(
    client=client,
    spreadsheet_id="template_id",
    output_spreadsheet_id="output_id",
    data=data
)
```

### CLI 사용법

```bash
# 기본 사용법
gsheet-render SPREADSHEET_ID data.json --credentials credentials.json

# 특정 시트만 렌더링
gsheet-render SPREADSHEET_ID data.json -s Sheet1 Sheet2

# 새 스프레드시트로 출력
gsheet-render SPREADSHEET_ID data.json -o OUTPUT_SPREADSHEET_ID
```

---

## 8. 의존성

```toml
[project]
dependencies = [
    "gspread>=6.0.0",
    "gspread-formatting>=1.1.0",  # Rich Text 필수
    "google-auth-oauthlib>=1.0.0",
]
```

---

## 9. 리스크 및 대응

| 리스크 | 영향 | 대응 |
|--------|------|------|
| Rich Text 서식 손실 | 높음 | 값 업데이트 전 서식 저장, 후 재적용 |
| Rate Limit 초과 | 중간 | BackOffHTTPClient + 명시적 대기 |
| 대용량 시트 | 중간 | 청크 단위 처리, 진행 상황 콜백 |
| API 변경 | 낮음 | gspread 버전 고정, 테스트 자동화 |

---

## 10. 템플릿 문법 (xlsx-template-renderer와 동일)

### 지원 문법

| 문법 | 예시 |
|------|------|
| 변수 | `{{ name }}`, `{{ user.email }}`, `{{ price * 1.1 }}` |
| for 루프 | `{% for item in items %}...{% endfor %}` |
| 조건문 | `{% if condition %}...{% elif %}...{% else %}...{% endif %}` |
| 변수 할당 | `{% set var = value %}` |
| 주석 | `{# 주석 #}` |
| 필터 | `{{ value\|default('N/A') }}`, `{{ items\|length }}` |
| 삼항 연산자 | `{{ 'yes' if condition else 'no' }}` |
| 루프 변수 | `{{ loop.index }}`, `{{ loop.first }}`, `{{ loop.last }}` |

### 제어문 규칙

- 제어문은 **빈 행의 A열에만** 위치
- 제어문이 있는 행은 렌더링 후 삭제됨
- 병합 셀은 제어문 행을 포함할 수 없음

상세한 문법은 [xlsx-template-renderer 문법 가이드](https://github.com/newmind/xlsx-template-renderer/blob/main/docs/SYNTAX.md) 참조.

---

## 11. 참고 자료

- [gspread 문서](https://docs.gspread.org/en/latest/)
- [gspread-formatting](https://github.com/robin900/gspread-formatting)
- [Google Sheets API 레퍼런스](https://developers.google.com/sheets/api/reference/rest)
- [Google Sheets API Limits](https://developers.google.com/sheets/api/limits)
- [xlsx-template-renderer](../xlsx-template-renderer)
