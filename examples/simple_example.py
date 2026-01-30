#!/usr/bin/env python3
"""
예제: gsheet-template-renderer 기본 사용법

테스트 기능:
- 변수 치환: {{ variable }}
- 반복문: {% for item in items %}...{% endfor %}
- 조건문: {% if %}...{% else %}...{% endif %}
- 필터: {{ value|default('N/A') }}, {{ items|length }}
- 루프 변수: {{ loop.index }}, {{ loop.first }}, {{ loop.last }}
"""

import gspread
from google.oauth2.service_account import Credentials
from pathlib import Path

from gsheet_template_renderer import SheetClient, render_template

# 설정
SCRIPT_DIR = Path(__file__).parent
PROJECT_ROOT = SCRIPT_DIR.parent
CREDENTIALS_PATH = PROJECT_ROOT / "credentials" / "mcp-google-sheets-service.json"
FOLDER_ID = "1kZph_2B2f0vxJIHuZnDjDQwT1ZeCc2RX"  # 공유 드라이브 폴더

SCOPES = [
    "https://www.googleapis.com/auth/spreadsheets",
    "https://www.googleapis.com/auth/drive",
]


def get_client():
    """gspread 클라이언트 생성"""
    creds = Credentials.from_service_account_file(str(CREDENTIALS_PATH), scopes=SCOPES)
    return gspread.authorize(creds)


def create_template(gc: gspread.Client) -> str:
    """템플릿 스프레드시트 생성"""
    print("1. Creating template spreadsheet...")

    ss = gc.create("simple_template", folder_id=FOLDER_ID)
    ws = ss.sheet1
    ws.update_title("리포트")

    # 템플릿 내용
    template = [
        ["{{ title }}"],
        ["작성일: {{ date }}"],
        [""],
        ["{# 아래는 상품 목록입니다 #}"],  # 주석 - 렌더링 시 제거됨
        [""],
        ["[ 상품 목록 ]"],
        ["번호", "상품명", "가격", "수량", "소계"],
        ["{% for item in items %}"],
        [
            "{{ loop.index }}",
            "{{ item.name }}",
            "{{ item.price }}",
            "{{ item.quantity }}",
            "{{ item.price * item.quantity }}",
        ],
        ["{% endfor %}"],
        [""],
        ["", "", "", "합계:", "{{ total }}"],
        [""],
        ["{% if discount %}"],
        ["할인 적용: {{ discount }}%"],
        ["{% else %}"],
        ["할인 없음"],
        ["{% endif %}"],
        [""],
        ["{% if memo %}"],
        ["메모: {{ memo }}"],
        ["{% endif %}"],
    ]

    ws.update(template, "A1")
    print(f"   Template created: {ss.id}")
    print(f"   URL: https://docs.google.com/spreadsheets/d/{ss.id}")

    return ss.id


def render_and_show(template_id: str, data: dict, name: str) -> str:
    """템플릿 복사 후 렌더링"""
    gc = get_client()

    # 템플릿 복사
    print(f"\n2. Copying template for '{name}'...")
    ss_copy = gc.copy(template_id, title=f"simple_output_{name}", folder_id=FOLDER_ID)

    # 렌더링
    print(f"3. Rendering with data...")
    client = SheetClient.from_service_account(str(CREDENTIALS_PATH))
    render_template(
        client=client,
        spreadsheet_id=ss_copy.id,
        data=data,
        sheets=["리포트"],
    )

    # 결과 출력
    print(f"\n4. Result ({name}):")
    print("=" * 60)
    ws = ss_copy.worksheet("리포트")
    for row in ws.get_all_values():
        if any(row):
            print(" | ".join(c for c in row if c))

    print(f"\n   Output: https://docs.google.com/spreadsheets/d/{ss_copy.id}")
    return ss_copy.id


def main():
    gc = get_client()

    # 템플릿 생성
    template_id = create_template(gc)

    # 테스트 데이터 1: 할인 있음
    data1 = {
        "title": "📊 2026년 1월 판매 리포트",
        "date": "2026-01-30",
        "items": [
            {"name": "노트북", "price": 1500000, "quantity": 2},
            {"name": "마우스", "price": 50000, "quantity": 10},
            {"name": "키보드", "price": 100000, "quantity": 5},
            {"name": "모니터", "price": 400000, "quantity": 3},
        ],
        "total": 5200000,
        "discount": 10,
        "memo": "분기 마감 세일 적용",
    }

    # 테스트 데이터 2: 할인 없음
    data2 = {
        "title": "📊 2026년 2월 판매 리포트",
        "date": "2026-02-15",
        "items": [
            {"name": "USB 허브", "price": 25000, "quantity": 20},
            {"name": "웹캠", "price": 80000, "quantity": 5},
        ],
        "total": 900000,
        "discount": None,  # 할인 없음 -> {% else %} 분기
        "memo": None,  # 메모 없음 -> {% if memo %} 건너뜀
    }

    # 렌더링 실행
    output1 = render_and_show(template_id, data1, "with_discount")
    output2 = render_and_show(template_id, data2, "no_discount")

    print("\n" + "=" * 60)
    print("✅ 예제 완료!")
    print("=" * 60)
    print(f"템플릿:    https://docs.google.com/spreadsheets/d/{template_id}")
    print(f"결과물 1:  https://docs.google.com/spreadsheets/d/{output1}")
    print(f"결과물 2:  https://docs.google.com/spreadsheets/d/{output2}")
    print("\n테스트된 기능:")
    print("  - {{ variable }} 변수 치환")
    print("  - {% for %}...{% endfor %} 반복문")
    print("  - {% if %}...{% else %}...{% endif %} 조건문")
    print("  - {{ loop.index }} 루프 변수")
    print("  - {{ item.price * item.quantity }} 산술 연산")
    print("  - {# comment #} 주석 (렌더링 시 제거)")


if __name__ == "__main__":
    main()
