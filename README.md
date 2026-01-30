# gsheet-template-renderer

Jinja2 스타일 문법을 사용하여 Google Sheets 템플릿을 렌더링하는 Python 라이브러리입니다.

> **Note**: 이 프로젝트는 [xlsx-template-renderer](../xlsx-template-renderer)의 Google Sheets 버전입니다.

## 주요 기능

- **변수 치환**: `{{ name }}`, `{{ user.email }}`, `{{ price * 1.1 }}`
- **반복문**: `{% for item in items %}...{% endfor %}`
- **조건문**: `{% if condition %}...{% elif %}...{% else %}...{% endif %}`
- **논리 연산자**: `{% if a and b %}`, `{% if a or b %}`, `{% if not a %}`
- **루프 변수**: `{{ loop.index }}`, `{{ loop.first }}`, `{{ loop.last }}`
- **필터**: `{{ value|default('N/A') }}`, `{{ items|length }}`
- **삼항 연산자**: `{{ 'yes' if condition else 'no' }}`
- **서식 유지**: 폰트, 배경색, 테두리, Rich Text 보존

## 설치

```bash
pip install gsheet-template-renderer
```

## 빠른 시작

```python
from gsheet_template_renderer import render_template, SheetClient

# Service Account 인증
client = SheetClient.from_service_account('credentials.json')

# 데이터 준비
data = {
    "title": "월간 리포트",
    "items": [
        {"name": "상품A", "price": 1000},
        {"name": "상품B", "price": 2000},
    ]
}

# 템플릿 렌더링
render_template(
    client=client,
    spreadsheet_id="your-spreadsheet-id",
    data=data
)
```

## 문서

- [템플릿 문법](docs/SYNTAX.md) - xlsx-template-renderer와 동일
- [구현 계획](docs/PLAN.md)

## 개발

```bash
# 개발 환경 설정
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -e ".[dev]"

# 테스트 실행
pytest
```

## 라이선스

MIT
