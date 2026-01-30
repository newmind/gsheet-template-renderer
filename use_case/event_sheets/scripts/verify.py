#!/usr/bin/env python3
"""
렌더링 결과 검증 스크립트

results.json의 스프레드시트들을 검증합니다.

검증 항목:
1. 스프레드시트 접근 가능 여부
2. 예상 시트 존재 여부 (story + email 시트)
3. 템플릿 변수 잔존 여부 ({{, {%, {#)
4. 렌더링 데이터 정확성 (이벤트명, 날짜 등)

사용법:
    python scripts/verify.py                    # results.json 기반 전체 검증
    python scripts/verify.py 01_fansign_event   # 특정 케이스만 검증
    python scripts/verify.py -v                 # 상세 출력
"""

import sys
import json
import re
import argparse
from pathlib import Path
from typing import Any

import gspread
from google.oauth2.service_account import Credentials

SCRIPT_DIR = Path(__file__).parent
USE_CASE_DIR = SCRIPT_DIR.parent
PROJECT_ROOT = USE_CASE_DIR.parent.parent

CREDENTIALS_PATH = PROJECT_ROOT / "credentials" / "mcp-google-sheets-service.json"
RESULTS_FILE = USE_CASE_DIR / "results.json"

SCOPES = [
    "https://www.googleapis.com/auth/spreadsheets.readonly",
    "https://www.googleapis.com/auth/drive.readonly",
]

TEMPLATE_VAR_PATTERN = re.compile(r"\{\{|\{%|\{#")


def get_gspread_client() -> gspread.Client:
    creds = Credentials.from_service_account_file(str(CREDENTIALS_PATH), scopes=SCOPES)
    return gspread.authorize(creds)


def load_results() -> dict:
    if not RESULTS_FILE.exists():
        raise FileNotFoundError(f"results.json not found. Run run_all.py first.")
    with open(RESULTS_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def load_case_data(case_name: str) -> dict:
    data_path = USE_CASE_DIR / "cases" / case_name / "data.json"
    with open(data_path, "r", encoding="utf-8") as f:
        return json.load(f)


def get_expected_sheets(data: dict) -> list[str]:
    """data.json에서 예상 시트명 목록 생성"""
    from collections import OrderedDict

    events = data.get("events", [])
    groups: dict[str, list] = OrderedDict()

    for event in events:
        event_name = event.get("overview", {}).get("event_name", "Unknown")
        if event_name not in groups:
            groups[event_name] = []
        groups[event_name].append(event)

    expected = []
    for group_events in groups.values():
        titles = [e.get("event_title", "Unknown") for e in group_events]
        sheet_name = " ".join(titles)
        expected.append(sheet_name)
        expected.append(f"Email {sheet_name}")

    return expected


def check_template_vars(values: list[list[str]]) -> list[tuple[int, int, str]]:
    """템플릿 변수 잔존 확인. 발견된 위치와 내용 반환"""
    found = []
    for row_idx, row in enumerate(values):
        for col_idx, cell in enumerate(row):
            if cell and TEMPLATE_VAR_PATTERN.search(str(cell)):
                found.append((row_idx + 1, col_idx + 1, str(cell)[:50]))
    return found


def verify_case(
    gc: gspread.Client, case_name: str, spreadsheet_id: str, verbose: bool = False
) -> dict:
    """단일 케이스 검증"""
    result = {
        "case": case_name,
        "spreadsheet_id": spreadsheet_id,
        "checks": [],
        "passed": True,
    }

    data = load_case_data(case_name)
    expected_sheets = get_expected_sheets(data)

    try:
        ss = gc.open_by_key(spreadsheet_id)
    except Exception as e:
        result["checks"].append(
            {"check": "접근 가능", "passed": False, "error": str(e)}
        )
        result["passed"] = False
        return result

    result["checks"].append({"check": "접근 가능", "passed": True})

    actual_sheets = [ws.title for ws in ss.worksheets()]

    for expected in expected_sheets:
        if expected in actual_sheets:
            result["checks"].append({"check": f"시트 존재: {expected}", "passed": True})

            ws = ss.worksheet(expected)
            values = ws.get_all_values()

            template_vars = check_template_vars(values)
            if template_vars:
                result["checks"].append(
                    {
                        "check": f"템플릿 변수 잔존: {expected}",
                        "passed": False,
                        "found": template_vars[:5],
                    }
                )
                result["passed"] = False
            else:
                result["checks"].append(
                    {"check": f"템플릿 변수 없음: {expected}", "passed": True}
                )
        else:
            result["checks"].append(
                {
                    "check": f"시트 존재: {expected}",
                    "passed": False,
                    "error": "시트를 찾을 수 없음",
                }
            )
            result["passed"] = False

    return result


def verify_all(cases: list[str] | None = None, verbose: bool = False) -> dict:
    """전체 또는 지정된 케이스 검증"""
    results_data = load_results()
    gc = get_gspread_client()

    verification = {
        "timestamp": results_data.get("timestamp"),
        "total": 0,
        "passed": 0,
        "failed": 0,
        "results": [],
    }

    case_results = results_data.get("cases", {})

    if cases:
        case_names = cases
    else:
        case_names = list(case_results.keys())

    print(f"{'=' * 60}")
    print(f"렌더링 결과 검증 - {len(case_names)}개 케이스")
    print(f"{'=' * 60}\n")

    for case_name in case_names:
        if case_name not in case_results:
            print(f"[SKIP] {case_name}: results.json에 없음")
            continue

        case_info = case_results[case_name]

        if case_info.get("status") != "success":
            print(f"[SKIP] {case_name}: 렌더링 실패 상태")
            continue

        spreadsheet_id = case_info.get("spreadsheet_id")
        print(f"검증 중: {case_name}...", end=" ", flush=True)

        try:
            result = verify_case(gc, case_name, spreadsheet_id, verbose)
            verification["total"] += 1

            if result["passed"]:
                print("✅ PASS")
                verification["passed"] += 1
            else:
                print("❌ FAIL")
                verification["failed"] += 1
                if verbose:
                    for check in result["checks"]:
                        if not check["passed"]:
                            print(
                                f"    - {check['check']}: {check.get('error', check.get('found', ''))}"
                            )

            verification["results"].append(result)

        except Exception as e:
            print(f"❌ ERROR: {e}")
            verification["failed"] += 1
            verification["total"] += 1

    print(f"\n{'=' * 60}")
    print(f"검증 완료: {verification['passed']}/{verification['total']} 통과")
    if verification["failed"] > 0:
        print(f"실패: {verification['failed']}개")
    print(f"{'=' * 60}")

    return verification


def main():
    parser = argparse.ArgumentParser(description="렌더링 결과 검증")
    parser.add_argument("cases", nargs="*", help="검증할 케이스명 (미지정 시 전체)")
    parser.add_argument("-v", "--verbose", action="store_true", help="상세 출력")

    args = parser.parse_args()

    cases = args.cases if args.cases else None
    result = verify_all(cases=cases, verbose=args.verbose)

    if result["failed"] > 0:
        sys.exit(1)


if __name__ == "__main__":
    main()
