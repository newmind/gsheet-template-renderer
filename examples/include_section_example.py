#!/usr/bin/env python3
"""
예제: include_section을 사용한 재사용 가능한 템플릿 컴포넌트

테스트 기능:
- {# define_section:이름 #}...{# enddefine_section #} 으로 섹션 정의
- {% include_section "시트명" "섹션명" %} 으로 섹션 삽입
- for 루프 내에서 include_section 사용
- if 조건문과 include_section 조합
- 섹션 내에서 for 루프 (중첩 데이터 처리)
- 변수로 시트 이름 참조: {% include_section 변수명 "섹션명" %}
"""

import gspread
from google.oauth2.service_account import Credentials
from pathlib import Path

from gsheet_template_renderer import SheetClient, render_template

# 설정
SCRIPT_DIR = Path(__file__).parent
PROJECT_ROOT = SCRIPT_DIR.parent
CREDENTIALS_PATH = PROJECT_ROOT / "credentials" / "mcp-google-sheets-service.json"
FOLDER_ID = "1kZph_2B2f0vxJIHuZnDjDQwT1ZeCc2RX"

SCOPES = [
    "https://www.googleapis.com/auth/spreadsheets",
    "https://www.googleapis.com/auth/drive",
]


def get_client():
    creds = Credentials.from_service_account_file(str(CREDENTIALS_PATH), scopes=SCOPES)
    return gspread.authorize(creds)


def create_template(gc: gspread.Client) -> str:
    """include_section 멀티시트 템플릿 생성"""
    print("1. Creating include_section template...")

    ss = gc.create("include_section_template", folder_id=FOLDER_ID)

    # ===== 메인 시트 =====
    ws_main = ss.sheet1
    ws_main.update_title("메인")

    main_template = [
        # 헤더 섹션 포함
        ['{% include_section "컴포넌트" "헤더" %}'],
        [""],
        # 본문 제목
        ["📋 주문 목록"],
        [""],
        # 주문별 반복
        ["{% for order in orders %}"],
        # 조건에 따라 다른 섹션 사용
        ["{% if order.is_vip %}"],
        ['{% include_section "컴포넌트" "VIP_주문" %}'],
        ["{% else %}"],
        ['{% include_section "컴포넌트" "일반_주문" %}'],
        ["{% endif %}"],
        [""],
        ["{% endfor %}"],
        # 푸터 섹션 포함
        ['{% include_section "컴포넌트" "푸터" %}'],
        [""],
        # 변수로 시트 이름 참조 테스트
        ["--- 변수 참조 테스트 ---"],
        ['{% include_section target_sheet "헤더" %}'],
    ]

    ws_main.update(main_template, "A1")

    # ===== 컴포넌트 시트 =====
    ws_comp = ss.add_worksheet("컴포넌트", rows=100, cols=10)

    component_template = [
        # 헤더 섹션 정의
        ["{# define_section:헤더 #}"],
        ["🏢 {{ company_name }}"],
        ["작성일: {{ report_date }}"],
        ["{# enddefine_section #}"],
        [""],
        # VIP 주문 섹션 정의
        ["{# define_section:VIP_주문 #}"],
        ["⭐ VIP 주문 #{{ order.id }}", "{{ order.customer }}", "{{ order.amount }}원"],
        # 섹션 내부에서 for 루프 - 주문 상품 목록
        ["{% for item in order.items %}"],
        ["  - {{ item.name }}", "{{ item.qty }}개", "{{ item.price }}원"],
        ["{% endfor %}"],
        ["{# enddefine_section #}"],
        [""],
        # 일반 주문 섹션 정의
        ["{# define_section:일반_주문 #}"],
        ["주문 #{{ order.id }}", "{{ order.customer }}", "{{ order.amount }}원"],
        # 섹션 내부에서 for 루프 - 주문 상품 목록
        ["{% for item in order.items %}"],
        ["  - {{ item.name }}", "{{ item.qty }}개", "{{ item.price }}원"],
        ["{% endfor %}"],
        ["{# enddefine_section #}"],
        [""],
        # 푸터 섹션 정의
        ["{# define_section:푸터 #}"],
        [""],
        ["총 {{ orders|length }}건의 주문"],
        ["문의: {{ contact_email }}"],
        ["{# enddefine_section #}"],
    ]

    ws_comp.update(component_template, "A1")

    print(f"   Template created: {ss.id}")
    return ss.id


def main():
    gc = get_client()

    # 템플릿 생성
    template_id = create_template(gc)

    # 테스트 데이터
    data = {
        "company_name": "메이크스타 쇼핑몰",
        "report_date": "2026-01-30",
        "contact_email": "support@makestar.com",
        "target_sheet": "컴포넌트",  # 변수로 시트 이름 참조 테스트용
        "orders": [
            {
                "id": 1001,
                "customer": "김철수",
                "amount": 150000,
                "is_vip": True,
                "items": [
                    {"name": "프리미엄 앨범", "qty": 2, "price": 50000},
                    {"name": "포토카드 세트", "qty": 1, "price": 50000},
                ],
            },
            {
                "id": 1002,
                "customer": "이영희",
                "amount": 35000,
                "is_vip": False,
                "items": [
                    {"name": "일반 앨범", "qty": 1, "price": 35000},
                ],
            },
            {
                "id": 1003,
                "customer": "박지민",
                "amount": 280000,
                "is_vip": True,
                "items": [
                    {"name": "한정판 앨범", "qty": 1, "price": 150000},
                    {"name": "굿즈 패키지", "qty": 2, "price": 65000},
                ],
            },
            {
                "id": 1004,
                "customer": "최수진",
                "amount": 42000,
                "is_vip": False,
                "items": [
                    {"name": "포스터 세트", "qty": 3, "price": 14000},
                ],
            },
        ],
    }

    # 템플릿 복사 후 렌더링 (메인 시트만)
    print("\n2. Copying and rendering...")
    ss_copy = gc.copy(template_id, title="include_section_output", folder_id=FOLDER_ID)

    client = SheetClient.from_service_account(str(CREDENTIALS_PATH))
    render_template(
        client=client,
        spreadsheet_id=ss_copy.id,
        data=data,
        sheets=["메인"],  # 메인 시트만 렌더링, 컴포넌트는 참조용
    )

    # 결과 출력
    print("\n3. Result:")
    print("=" * 70)
    ws = ss_copy.worksheet("메인")
    for row in ws.get_all_values():
        if any(row):
            print(" | ".join(c for c in row if c))

    print("\n" + "=" * 70)
    print("✅ include_section 예제 완료!")
    print(f"템플릿: https://docs.google.com/spreadsheets/d/{template_id}")
    print(f"결과물: https://docs.google.com/spreadsheets/d/{ss_copy.id}")
    print("\n테스트된 기능:")
    print("  - {# define_section:이름 #} 섹션 정의")
    print('  - {% include_section "시트명" "섹션명" %} 섹션 삽입')
    print("  - for 루프 내에서 include_section 사용")
    print("  - if 조건문과 include_section 조합 (VIP/일반 분기)")
    print("  - 섹션 내부에서 for 루프 (order.items 순회)")
    print("  - 중첩 데이터 context 전달")
    print('  - 변수로 시트 이름 참조: {% include_section target_sheet "섹션" %}')


if __name__ == "__main__":
    main()
