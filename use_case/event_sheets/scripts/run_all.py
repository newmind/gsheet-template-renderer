#!/usr/bin/env python3
"""
모든 테스트 케이스 실행 스크립트

14개의 이벤트 시트 테스트 케이스를 순차적으로 실행하고 결과를 저장합니다.

사용법:
    python scripts/run_all.py           # 전체 실행
    python scripts/run_all.py -v        # 상세 출력
    python scripts/run_all.py --dry-run # 실행 없이 케이스 목록만 출력
"""

import sys
import json
import argparse
from pathlib import Path
from datetime import datetime

# 프로젝트 루트 추가
SCRIPT_DIR = Path(__file__).parent
USE_CASE_DIR = SCRIPT_DIR.parent
PROJECT_ROOT = USE_CASE_DIR.parent.parent
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from render_event_sheets import render_event_sheets

# 테스트 케이스 목록 (순서대로)
TEST_CASES = [
    "01_fansign_event",
    "02_photo_event",
    "03_game_event",
    "04_bakery_event",
    "05_daily_host",
    "06_special_event_gacha",
    "07_special_event_other",
    "08_videocall_event",
    "09_videocall_event_unit",
    "10_videocall_event_individual",
    "11_online_twoshot_event",
    "12_combo_1_2_and_3",
    "13_combo_1_2_and_3_4",
    "14_combo_1_2_3_and_4",
]

# 결과 저장 파일
RESULTS_FILE = USE_CASE_DIR / "results.json"


def run_all_cases(verbose: bool = False, dry_run: bool = False) -> dict:
    """모든 테스트 케이스 실행"""
    results = {
        "timestamp": datetime.now().isoformat(),
        "total": len(TEST_CASES),
        "success": 0,
        "failed": 0,
        "cases": {},
    }

    print(f"=" * 60)
    print(f"이벤트 시트 테스트 - {len(TEST_CASES)}개 케이스")
    print(f"=" * 60)

    if dry_run:
        print("\n[DRY RUN] 실행하지 않고 케이스 목록만 출력합니다.\n")
        for i, case_name in enumerate(TEST_CASES, 1):
            data_path = USE_CASE_DIR / "cases" / case_name / "data.json"
            exists = "✓" if data_path.exists() else "✗"
            print(f"  {i:2}. [{exists}] {case_name}")
        return results

    print()

    for i, case_name in enumerate(TEST_CASES, 1):
        data_path = USE_CASE_DIR / "cases" / case_name / "data.json"

        print(f"[{i:2}/{len(TEST_CASES)}] {case_name}...", end=" ", flush=True)

        if not data_path.exists():
            print("❌ data.json 없음")
            results["failed"] += 1
            results["cases"][case_name] = {
                "status": "error",
                "error": "data.json not found",
            }
            continue

        try:
            spreadsheet_id = render_event_sheets(data_path, verbose=verbose)
            print(f"✅ {spreadsheet_id}")
            results["success"] += 1
            results["cases"][case_name] = {
                "status": "success",
                "spreadsheet_id": spreadsheet_id,
                "url": f"https://docs.google.com/spreadsheets/d/{spreadsheet_id}",
            }
        except Exception as e:
            print(f"❌ {e}")
            results["failed"] += 1
            results["cases"][case_name] = {"status": "error", "error": str(e)}

    # 결과 저장
    with open(RESULTS_FILE, "w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=2)

    # 요약 출력
    print()
    print(f"=" * 60)
    print(f"완료: {results['success']}/{results['total']} 성공")
    if results["failed"] > 0:
        print(f"실패: {results['failed']}개")
    print(f"결과 저장: {RESULTS_FILE}")
    print(f"=" * 60)

    return results


def main():
    parser = argparse.ArgumentParser(description="모든 이벤트 시트 테스트 케이스 실행")
    parser.add_argument("-v", "--verbose", action="store_true", help="상세 출력")
    parser.add_argument(
        "--dry-run", action="store_true", help="실행 없이 케이스 목록만 출력"
    )

    args = parser.parse_args()

    results = run_all_cases(verbose=args.verbose, dry_run=args.dry_run)

    # 실패가 있으면 exit code 1
    if results.get("failed", 0) > 0:
        sys.exit(1)


if __name__ == "__main__":
    main()
