#!/usr/bin/env python3
"""
예제: 고급 기능 테스트

테스트 기능:
- 필터: default, length, join, upper, lower, title, trim, replace, round, abs, int, float, first, last
- 필터 체이닝: {{ value|trim|upper }}
- 삼항 연산자: {{ 'A' if condition else 'B' }}
- 논리 연산자: and, or, not
- in 연산자: {% if item in items %}
- 중첩 데이터 접근: {{ item.details.category }}
- set 변수 할당: {% set var = value %}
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
    """고급 기능 템플릿 생성"""
    print("1. Creating advanced template...")

    ss = gc.create("advanced_template", folder_id=FOLDER_ID)
    ws = ss.sheet1
    ws.update_title("고급테스트")

    template = [
        # 헤더
        ["{{ company_name }} 직원 현황"],
        ["작성일: {{ report_date }}"],
        ["부제: {{ subtitle|default('부제 없음') }}"],  # default 필터
        [""],
        # 부서 목록 (join 필터)
        ["부서 목록: {{ department_names|join(', ') }}"],
        [""],
        # 부서별 반복
        ["{% for dept in departments %}"],
        # loop 변수 테스트
        [
            "{{ loop.index }}. {{ dept.name }} ({{ dept.employees|length }}명)"
        ],  # loop.index, length 필터
        # loop.first 테스트
        ["{% if loop.first %}"],
        ["  ⭐ 첫 번째 부서입니다"],
        ["{% endif %}"],
        # and 연산자 테스트
        ["{% if dept.is_active and dept.employees %}"],
        ["  ✅ 활성 부서"],
        ["{% endif %}"],
        # 직원 테이블
        ["  No", "이름", "직책", "급여", "상태", "등급"],
        # 직원 반복
        ["  {% for emp in dept.employees %}"],
        # 삼항 연산자 + in 연산자 테스트
        [
            "  {{ loop.index }}",
            "{{ emp.name }}",
            "{{ emp.position }}",
            "{{ emp.salary }}",
            "{{ '재직' if emp.status == 'active' else '휴직' }}",  # 삼항 연산자
            "{{ '시니어' if emp.position in senior_positions else '주니어' }}",
        ],  # in 연산자
        ["  {% endfor %}"],
        # 부서 요약 (default 필터)
        ["  평균급여: {{ dept.avg_salary|default('계산중') }}"],
        # loop.last 테스트 (마지막이 아니면 구분선)
        ["{% if not loop.last %}"],
        ["  ─────────────────────────"],
        ["{% endif %}"],
        ["{% endfor %}"],
        [""],
        # 전체 요약
        ["=== 전체 요약 ==="],
        [
            "총 직원: {{ total_employees }}명 ({{ departments|length }}개 부서)"
        ],  # length 필터
        [""],
        # or 연산자 테스트
        ["{% if show_footer or debug_mode %}"],
        ["📋 이 리포트는 자동 생성되었습니다."],
        ["{% endif %}"],
        [""],
        # === 필터 테스트 섹션 ===
        ["=== 필터 테스트 ==="],
        ["upper: {{ test_name|upper }}"],
        ["lower: {{ test_name|lower }}"],
        ["title: {{ test_title_text|title }}"],
        ["trim: [{{ test_spaces|trim }}]"],
        ["replace: {{ test_replace|replace('world', 'Korea') }}"],
        ["round: {{ test_float|round(2) }}"],
        ["abs: {{ test_negative|abs }}"],
        ["int: {{ test_float|int }}"],
        ["float: {{ test_int_str|float }}"],
        ["first: {{ test_list|first }}"],
        ["last: {{ test_list|last }}"],
        ["chained: {{ test_spaces|trim|upper }}"],  # 필터 체이닝
        [""],
        # set 변수 테스트
        ["=== set 변수 테스트 ==="],
        ["{% set greeting = 'Hello, World!' %}"],
        ["greeting: {{ greeting }}"],
        ["{% set total = 100 + 200 %}"],
        ["total: {{ total }}"],
    ]

    ws.update(template, "A1")
    print(f"   Template created: {ss.id}")
    return ss.id


def main():
    gc = get_client()

    # 템플릿 생성
    template_id = create_template(gc)

    # 테스트 데이터
    data = {
        "company_name": "🏢 메이크스타",
        "report_date": "2026-01-30",
        "subtitle": None,  # default 필터 테스트
        "senior_positions": ["시니어 개발자", "테크 리드", "PM", "팀장"],
        "department_names": ["개발팀", "기획팀", "디자인팀"],
        "show_footer": True,
        "debug_mode": False,
        # 필터 테스트 데이터
        "test_name": "Hello World",
        "test_title_text": "hello world example",
        "test_spaces": "  trimmed  ",
        "test_replace": "hello world",
        "test_float": 3.14159,
        "test_negative": -42,
        "test_int_str": "123",
        "test_list": ["apple", "banana", "cherry"],
        "departments": [
            {
                "name": "개발팀",
                "is_active": True,
                "employees": [
                    {
                        "name": "김철수",
                        "position": "시니어 개발자",
                        "salary": 7500000,
                        "status": "active",
                    },
                    {
                        "name": "이영희",
                        "position": "주니어 개발자",
                        "salary": 4500000,
                        "status": "active",
                    },
                    {
                        "name": "박민수",
                        "position": "테크 리드",
                        "salary": 9000000,
                        "status": "active",
                    },
                ],
                "avg_salary": "7,000,000원",
            },
            {
                "name": "기획팀",
                "is_active": True,
                "employees": [
                    {
                        "name": "정지민",
                        "position": "PM",
                        "salary": 6500000,
                        "status": "active",
                    },
                    {
                        "name": "최수진",
                        "position": "기획자",
                        "salary": 5000000,
                        "status": "leave",
                    },
                ],
                "avg_salary": "5,750,000원",
            },
            {
                "name": "디자인팀",
                "is_active": True,
                "employees": [
                    {
                        "name": "한예린",
                        "position": "UI 디자이너",
                        "salary": 5500000,
                        "status": "active",
                    },
                ],
                "avg_salary": None,  # default 필터 테스트
            },
        ],
        "total_employees": 6,
    }

    # 템플릿 복사 후 렌더링
    print("\n2. Copying and rendering...")
    ss_copy = gc.copy(template_id, title="advanced_output", folder_id=FOLDER_ID)

    client = SheetClient.from_service_account(str(CREDENTIALS_PATH))
    render_template(
        client=client,
        spreadsheet_id=ss_copy.id,
        data=data,
        sheets=["고급테스트"],
    )

    # 결과 출력
    print("\n3. Result:")
    print("=" * 70)
    ws = ss_copy.worksheet("고급테스트")
    for row in ws.get_all_values():
        if any(row):
            print(" | ".join(c for c in row if c))

    print("\n" + "=" * 70)
    print("✅ 고급 예제 완료!")
    print(f"템플릿: https://docs.google.com/spreadsheets/d/{template_id}")
    print(f"결과물: https://docs.google.com/spreadsheets/d/{ss_copy.id}")
    print("\n테스트된 기능:")
    print(
        "  - 필터: default, length, join, upper, lower, title, trim, replace, round, abs, int, float, first, last"
    )
    print("  - 필터 체이닝: {{ value|trim|upper }}")
    print("  - 삼항 연산자: {{ 'A' if condition else 'B' }}")
    print("  - 논리 연산자: and, or, not")
    print("  - in 연산자: {% if item in items %}")
    print("  - 루프 변수: loop.index, loop.first, loop.last")
    print("  - set 변수 할당: {% set var = value %}")


if __name__ == "__main__":
    main()
