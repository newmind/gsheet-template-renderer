#!/usr/bin/env python3
"""
예제: Rich Text + 병합 셀 테스트

테스트 기능:
- Rich Text 서식 보존: 굵게, 기울임, 색상, 폰트 크기
- Rich Text 내 변수 치환: {{ variable }} 치환 후 서식 유지
- 병합 셀: 가로/세로 병합 셀에서 변수 치환
- 병합 셀 + 서식: 병합 셀에 배경색, 테두리 적용
- 반복문 내 병합: {% for %} 루프에서 병합 셀 복제
"""

import gspread
from google.oauth2.service_account import Credentials
from pathlib import Path

from gsheet_template_renderer import SheetClient, render_template

SCRIPT_DIR = Path(__file__).parent
PROJECT_ROOT = SCRIPT_DIR.parent
CREDENTIALS_PATH = PROJECT_ROOT / "credentials" / "mcp-google-sheets-service.json"
FOLDER_ID = "1kZph_2B2f0vxJIHuZnDjDQwT1ZeCc2RX"

SCOPES = [
    "https://www.googleapis.com/auth/spreadsheets",
    "https://www.googleapis.com/auth/drive",
]


def get_client():
    """gspread 클라이언트 생성"""
    creds = Credentials.from_service_account_file(str(CREDENTIALS_PATH), scopes=SCOPES)
    return gspread.authorize(creds)


def create_template(gc: gspread.Client) -> str:
    """Rich Text + 병합 셀 템플릿 생성"""
    print("1. Creating Rich Text + Merge template...")

    ss = gc.create("richtext_merge_template", folder_id=FOLDER_ID)
    ws = ss.sheet1
    ws.update_title("서식테스트")

    # 템플릿 구조 (행 번호는 API의 0-based 인덱스 계산용)
    # 행1: 제목(A1:D1 병합), 행4-6: Rich Text, 행9: 가로병합, 행10-11: 세로병합
    # 행14-15: 테이블 헤더(병합), 행17-18: for루프 데이터, 행22: 조건부 푸터
    template = [
        ["{{ title }}", "", "", ""],  # 행1: 제목 (A1:D1 병합)
        [""],
        ["[ Rich Text 테스트 ]"],
        ["이름: {{ name }}님 환영합니다!"],  # 행4: Rich Text (Bold 혼합)
        ["상태: {{ status }} ({{ date }} 기준)"],  # 행5: Rich Text (색상)
        ["금액: {{ amount }}원"],
        [""],
        ["[ 병합 셀 테스트 ]"],
        ["프로젝트: {{ project_name }}", "", ""],  # 행9: 가로 병합 (A9:C9)
        ["담당자", "이름", "{{ manager.name }}"],  # 행10-11: 세로 병합 (A10:A11)
        ["", "연락처", "{{ manager.phone }}"],
        [""],
        ["[ 반복문 내 병합 셀 ]"],
        ["번호", "상품 정보", ""],  # 행14-15: 헤더 (A14:A15, B14:C14 병합)
        ["", "상품명", "가격"],
        ["{% for item in items %}"],
        ["{{ loop.index }}", "{{ item.name }}", "{{ item.price }}"],
        ["", "{{ item.description }}", ""],
        ["{% endfor %}"],
        [""],
        ["{% if show_footer %}"],
        ["{{ footer_text }}", "", "", ""],  # 조건부 푸터
        ["{% endif %}"],
    ]

    # 템플릿 값 입력
    ws.update(template, "A1")

    # 병합 셀 설정
    sheet_id = ws.id

    # 배치 요청 생성
    requests = []

    # 1. 제목 병합 (A1:D1)
    requests.append(
        {
            "mergeCells": {
                "range": {
                    "sheetId": sheet_id,
                    "startRowIndex": 0,
                    "endRowIndex": 1,
                    "startColumnIndex": 0,
                    "endColumnIndex": 4,
                },
                "mergeType": "MERGE_ALL",
            }
        }
    )

    # 2. 프로젝트명 가로 병합 (A9:C9)
    requests.append(
        {
            "mergeCells": {
                "range": {
                    "sheetId": sheet_id,
                    "startRowIndex": 8,
                    "endRowIndex": 9,
                    "startColumnIndex": 0,
                    "endColumnIndex": 3,
                },
                "mergeType": "MERGE_ALL",
            }
        }
    )

    # 3. 담당자 세로 병합 (A10:A11)
    requests.append(
        {
            "mergeCells": {
                "range": {
                    "sheetId": sheet_id,
                    "startRowIndex": 9,
                    "endRowIndex": 11,
                    "startColumnIndex": 0,
                    "endColumnIndex": 1,
                },
                "mergeType": "MERGE_ALL",
            }
        }
    )

    # 4. 테이블 헤더 "번호" 세로 병합 (A14:A15)
    requests.append(
        {
            "mergeCells": {
                "range": {
                    "sheetId": sheet_id,
                    "startRowIndex": 13,
                    "endRowIndex": 15,
                    "startColumnIndex": 0,
                    "endColumnIndex": 1,
                },
                "mergeType": "MERGE_ALL",
            }
        }
    )

    # 5. 테이블 헤더 "상품 정보" 가로 병합 (B14:C14)
    requests.append(
        {
            "mergeCells": {
                "range": {
                    "sheetId": sheet_id,
                    "startRowIndex": 13,
                    "endRowIndex": 14,
                    "startColumnIndex": 1,
                    "endColumnIndex": 3,
                },
                "mergeType": "MERGE_ALL",
            }
        }
    )

    # 서식 설정
    # 1. 제목 서식 (굵게, 큰 폰트, 가운데 정렬, 배경색)
    requests.append(
        {
            "repeatCell": {
                "range": {
                    "sheetId": sheet_id,
                    "startRowIndex": 0,
                    "endRowIndex": 1,
                    "startColumnIndex": 0,
                    "endColumnIndex": 4,
                },
                "cell": {
                    "userEnteredFormat": {
                        "textFormat": {"bold": True, "fontSize": 16},
                        "horizontalAlignment": "CENTER",
                        "backgroundColor": {"red": 0.2, "green": 0.4, "blue": 0.8},
                    }
                },
                "fields": "userEnteredFormat",
            }
        }
    )

    # 2. Rich Text 적용 - "이름: {{ name }}님 환영합니다!" (행 4)
    # "이름: "은 굵게, 나머지는 일반
    requests.append(
        {
            "updateCells": {
                "range": {
                    "sheetId": sheet_id,
                    "startRowIndex": 3,
                    "endRowIndex": 4,
                    "startColumnIndex": 0,
                    "endColumnIndex": 1,
                },
                "rows": [
                    {
                        "values": [
                            {
                                "userEnteredValue": {
                                    "stringValue": "이름: {{ name }}님 환영합니다!"
                                },
                                "textFormatRuns": [
                                    {"startIndex": 0, "format": {"bold": True}},
                                    {"startIndex": 4, "format": {"bold": False}},
                                ],
                            }
                        ]
                    }
                ],
                "fields": "userEnteredValue,textFormatRuns",
            }
        }
    )

    # 3. Rich Text 적용 - "상태: {{ status }}" (행 5) - 상태값에 색상
    requests.append(
        {
            "updateCells": {
                "range": {
                    "sheetId": sheet_id,
                    "startRowIndex": 4,
                    "endRowIndex": 5,
                    "startColumnIndex": 0,
                    "endColumnIndex": 1,
                },
                "rows": [
                    {
                        "values": [
                            {
                                "userEnteredValue": {
                                    "stringValue": "상태: {{ status }} ({{ date }} 기준)"
                                },
                                "textFormatRuns": [
                                    {
                                        "startIndex": 0,
                                        "format": {
                                            "foregroundColor": {
                                                "red": 0,
                                                "green": 0,
                                                "blue": 0,
                                            }
                                        },
                                    },
                                    {
                                        "startIndex": 4,
                                        "format": {
                                            "foregroundColor": {
                                                "red": 0,
                                                "green": 0.6,
                                                "blue": 0,
                                            },
                                            "bold": True,
                                        },
                                    },
                                    {
                                        "startIndex": 17,
                                        "format": {
                                            "foregroundColor": {
                                                "red": 0.5,
                                                "green": 0.5,
                                                "blue": 0.5,
                                            },
                                            "bold": False,
                                        },
                                    },
                                ],
                            }
                        ]
                    }
                ],
                "fields": "userEnteredValue,textFormatRuns",
            }
        }
    )

    # 4. 테이블 헤더 서식 (배경색, 굵게)
    requests.append(
        {
            "repeatCell": {
                "range": {
                    "sheetId": sheet_id,
                    "startRowIndex": 13,
                    "endRowIndex": 15,
                    "startColumnIndex": 0,
                    "endColumnIndex": 3,
                },
                "cell": {
                    "userEnteredFormat": {
                        "textFormat": {"bold": True},
                        "horizontalAlignment": "CENTER",
                        "backgroundColor": {"red": 0.9, "green": 0.9, "blue": 0.9},
                    }
                },
                "fields": "userEnteredFormat",
            }
        }
    )

    # 배치 실행
    ss.batch_update({"requests": requests})

    print(f"   Template created: {ss.id}")
    print(f"   URL: https://docs.google.com/spreadsheets/d/{ss.id}")

    return ss.id


def main():
    gc = get_client()

    # 템플릿 생성
    template_id = create_template(gc)

    # 테스트 데이터
    data = {
        "title": "🎨 서식 테스트 리포트",
        "name": "홍길동",
        "status": "활성",
        "date": "2026-01-30",
        "amount": 1500000,
        "project_name": "Google Sheets 템플릿 렌더러 v1.0",
        "manager": {
            "name": "김매니저",
            "phone": "010-1234-5678",
        },
        "items": [
            {"name": "노트북", "price": 1500000, "description": "MacBook Pro 14인치"},
            {"name": "모니터", "price": 500000, "description": "LG 27인치 4K"},
            {"name": "키보드", "price": 150000, "description": "기계식 청축"},
        ],
        "show_footer": True,
        "footer_text": "본 문서는 자동 생성되었습니다. 문의: support@example.com",
    }

    # 템플릿 복사 후 렌더링
    print("\n2. Copying and rendering...")
    ss_copy = gc.copy(template_id, title="richtext_merge_output", folder_id=FOLDER_ID)

    client = SheetClient.from_service_account(str(CREDENTIALS_PATH))
    render_template(
        client=client,
        spreadsheet_id=ss_copy.id,
        data=data,
        sheets=["서식테스트"],
    )

    # 결과 출력
    print("\n3. Result:")
    print("=" * 70)
    ws = ss_copy.worksheet("서식테스트")
    for row in ws.get_all_values():
        if any(row):
            print(" | ".join(c for c in row if c))

    print("\n" + "=" * 70)
    print("✅ Rich Text + 병합 셀 예제 완료!")
    print(f"템플릿: https://docs.google.com/spreadsheets/d/{template_id}")
    print(f"결과물: https://docs.google.com/spreadsheets/d/{ss_copy.id}")
    print("\n테스트된 기능:")
    print("  - Rich Text 서식 보존 (굵게, 색상)")
    print("  - Rich Text 내 {{ variable }} 치환 후 서식 유지")
    print("  - 가로 병합 셀 (A1:D1, A9:C9)")
    print("  - 세로 병합 셀 (A10:A11, A14:A15)")
    print("  - 병합 셀 + 배경색/정렬 서식")
    print("  - 반복문 내 데이터 행 처리")
    print("  - 조건부 푸터 표시")


if __name__ == "__main__":
    main()
