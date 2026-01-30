#!/usr/bin/env python3
"""
이벤트 시트 렌더링 스크립트 (Google Sheets 버전)

템플릿 스프레드시트를 복사하고, story-template 시트를 event_name 기준으로 복사하여 렌더링합니다.

동작:
1. 템플릿 스프레드시트를 복사하여 새 스프레드시트 생성
2. data.json에서 events를 event_name 기준으로 그룹화
3. 각 그룹별로 story-template 시트를 복사하여 새 시트 생성
4. 시트명: event_title들 조합 (예: "1부 대면 팬사인회 2부 포토회")
5. 각 시트에 해당 그룹의 이벤트 데이터로 렌더링
6. 템플릿 시트들 삭제
7. 저장
"""

import sys
import json
import argparse
from pathlib import Path
from collections import OrderedDict
from typing import Any

import gspread
from google.oauth2.service_account import Credentials

# 프로젝트 루트 추가
SCRIPT_DIR = Path(__file__).parent
PROJECT_ROOT = SCRIPT_DIR.parent.parent.parent
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from gsheet_template_renderer import SheetClient, render_template

# 설정
CREDENTIALS_PATH = PROJECT_ROOT / "credentials" / "mcp-google-sheets-service.json"
TEMPLATE_ID = "19xHbVUdOvmw6wFYFEWLQq2X0vrH3BxyGDbC6DlVhuGU"
OUTPUT_FOLDER_ID = "1kZph_2B2f0vxJIHuZnDjDQwT1ZeCc2RX"  # 공유 드라이브 폴더

SCOPES = [
    "https://www.googleapis.com/auth/spreadsheets",
    "https://www.googleapis.com/auth/drive",
]

# 템플릿 시트 설정: {템플릿명: 접두사}
TEMPLATE_CONFIGS = {
    "story-template": "",  # 접두사 없음
    "email-template": "Email ",  # "Email " 접두사
}


def get_gspread_client() -> gspread.Client:
    creds = Credentials.from_service_account_file(str(CREDENTIALS_PATH), scopes=SCOPES)
    return gspread.authorize(creds)


def load_data(data_path: Path) -> dict[str, Any]:
    with open(data_path, "r", encoding="utf-8") as f:
        return json.load(f)


def group_events_by_name(events: list[dict]) -> dict[str, list[dict]]:
    """events를 event_name 기준으로 그룹화"""
    groups: dict[str, list[dict]] = OrderedDict()

    for event in events:
        event_name = event.get("overview", {}).get("event_name", "Unknown")
        if event_name not in groups:
            groups[event_name] = []
        groups[event_name].append(event)

    return groups


def sanitize_sheet_name(name: str) -> str:
    """시트명에서 Excel/Sheets가 허용하지 않는 문자 제거"""
    invalid_chars = [":", "\\", "/", "?", "*", "[", "]"]
    for char in invalid_chars:
        name = name.replace(char, "")
    # 시트명 길이 제한 (100자)
    if len(name) > 100:
        name = name[:97] + "..."
    return name


def get_sheet_name(events_group: list[dict], prefix: str = "") -> str:
    """이벤트 그룹에서 시트명 생성"""
    titles = [e.get("event_title", "Unknown") for e in events_group]
    name = prefix + " ".join(titles)
    return sanitize_sheet_name(name)


def copy_sheet(
    ss: gspread.Spreadsheet, source_name: str, target_name: str
) -> gspread.Worksheet:
    """시트 복사"""
    source = ss.worksheet(source_name)
    target = source.duplicate(new_sheet_name=target_name)
    return target


def render_event_sheets(
    data_path: Path, output_title: str | None = None, verbose: bool = False
) -> str:
    """
    이벤트 시트 렌더링

    Args:
        data_path: data.json 파일 경로
        output_title: 출력 스프레드시트 제목 (None이면 자동 생성)
        verbose: 상세 출력 여부

    Returns:
        생성된 스프레드시트 ID
    """
    gc = get_gspread_client()

    # 1. data.json 로드
    data = load_data(data_path)
    events = data.get("events", [])

    if not events:
        raise ValueError("events가 비어있습니다")

    # 2. 출력 제목 결정 (케이스 폴더 이름 사용)
    if output_title is None:
        case_name = data_path.parent.name  # e.g., "01_fansign_event"
        output_title = f"[UseCase] {case_name}"

    if verbose:
        print(f"데이터: {data_path}")
        print(f"이벤트 수: {len(events)}")

    # 3. events를 event_name 기준으로 그룹화
    groups = group_events_by_name(events)

    if verbose:
        print(f"이벤트 그룹: {len(groups)}개")
        for event_name, group_events in groups.items():
            print(f"  - {event_name}: {len(group_events)}개 이벤트")

    # 4. 템플릿 스프레드시트 복사
    if verbose:
        print(f"\n템플릿 복사 중...")

    ss = gc.copy(TEMPLATE_ID, title=output_title, folder_id=OUTPUT_FOLDER_ID)

    if verbose:
        print(f"  생성됨: {ss.id}")
        print(f"  URL: https://docs.google.com/spreadsheets/d/{ss.id}")

    # 5. 각 템플릿별, 각 그룹별로 시트 복사
    created_sheets: list[str] = []
    sheet_to_group: list[tuple[str, list[dict]]] = []

    if verbose:
        print(f"\n시트 복사 중...")

    for template_name, prefix in TEMPLATE_CONFIGS.items():
        if verbose:
            print(f"  템플릿: '{template_name}'")

        for event_name, group_events in groups.items():
            sheet_name = get_sheet_name(group_events, prefix)

            if verbose:
                print(f"    시트 생성: '{sheet_name}'")

            copy_sheet(ss, template_name, sheet_name)
            created_sheets.append(sheet_name)
            sheet_to_group.append((sheet_name, group_events))

    # 6. 각 시트별로 렌더링
    if verbose:
        print(f"\n렌더링 중...")

    client = SheetClient.from_service_account(str(CREDENTIALS_PATH))

    for sheet_name, group_events in sheet_to_group:
        # 해당 그룹의 events만 포함된 데이터 생성
        group_data = {**data, "events": group_events}

        if verbose:
            print(f"  렌더링: '{sheet_name}' ({len(group_events)}개 이벤트)")

        # 해당 시트만 렌더링
        render_template(
            client=client, spreadsheet_id=ss.id, data=group_data, sheets=[sheet_name]
        )

    # 7. 템플릿 시트들 삭제
    if verbose:
        print(f"\n템플릿 시트 삭제 중...")

    # 시트 목록 새로고침
    ss = gc.open_by_key(ss.id)

    for template_name in TEMPLATE_CONFIGS.keys():
        try:
            template_sheet = ss.worksheet(template_name)
            ss.del_worksheet(template_sheet)
            if verbose:
                print(f"  삭제: '{template_name}'")
        except gspread.WorksheetNotFound:
            pass

    return ss.id


def main():
    parser = argparse.ArgumentParser(
        description="이벤트 시트 렌더링 스크립트 (Google Sheets)"
    )
    parser.add_argument("data", help="data.json 파일 경로")
    parser.add_argument(
        "-t", "--title", help="출력 스프레드시트 제목 (미지정 시 자동 생성)"
    )
    parser.add_argument("-v", "--verbose", action="store_true", help="상세 출력")

    args = parser.parse_args()
    data_path = Path(args.data)

    if not data_path.exists():
        print(f"오류: 데이터 파일을 찾을 수 없습니다: {data_path}")
        sys.exit(1)

    try:
        spreadsheet_id = render_event_sheets(
            data_path, output_title=args.title, verbose=args.verbose
        )

        print(f"\n완료!")
        print(f"스프레드시트 ID: {spreadsheet_id}")
        print(f"URL: https://docs.google.com/spreadsheets/d/{spreadsheet_id}")

    except Exception as e:
        print(f"오류: {e}")
        import traceback

        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
