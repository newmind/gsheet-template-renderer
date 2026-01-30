# 이벤트 시트 테스트 케이스

gsheet-template-renderer를 사용한 K-POP 이벤트 시트 생성 테스트입니다.

## 빠른 시작

```bash
cd /Users/jgkim/src/makestar/ax/gsheet-template-renderer
source .venv/bin/activate

# 전체 14개 케이스 실행
python use_case/event_sheets/scripts/run_all.py

# 결과 검증
python use_case/event_sheets/scripts/verify.py
```

## 템플릿 스프레드시트

- **ID**: `19xHbVUdOvmw6wFYFEWLQq2X0vrH3BxyGDbC6DlVhuGU`
- **URL**: https://docs.google.com/spreadsheets/d/19xHbVUdOvmw6wFYFEWLQq2X0vrH3BxyGDbC6DlVhuGU

| 시트명 | 용도 |
|-------|------|
| `story-template` | 메인 이벤트 스토리 템플릿 |
| `email-template` | 당첨자 안내 메일 템플릿 |
| `안내메일` | 메일 섹션 정의 (`include_section` 대상) |

## 스크립트

### 1. run_all.py - 전체 실행

```bash
# 전체 14개 케이스 실행
python use_case/event_sheets/scripts/run_all.py

# 상세 출력
python use_case/event_sheets/scripts/run_all.py -v

# 실행 없이 케이스 목록만 확인
python use_case/event_sheets/scripts/run_all.py --dry-run
```

실행 결과는 `results.json`에 저장됩니다.

### 2. verify.py - 결과 검증

```bash
# 전체 검증 (results.json 기반)
python use_case/event_sheets/scripts/verify.py

# 특정 케이스만 검증
python use_case/event_sheets/scripts/verify.py 01_fansign_event 12_combo_1_2_and_3

# 상세 출력
python use_case/event_sheets/scripts/verify.py -v
```

검증 항목:
- 스프레드시트 접근 가능 여부
- 예상 시트 존재 여부 (story + email)
- 템플릿 변수 잔존 여부 (`{{`, `{%`, `{#`)

### 3. render_event_sheets.py - 개별 실행

```bash
# 단일 케이스 실행
python use_case/event_sheets/scripts/render_event_sheets.py \
    use_case/event_sheets/cases/01_fansign_event/data.json -v
```

## 테스트 케이스 (14개)

### 대면 이벤트 (4종)
| 케이스 | 이벤트 타입 | 설명 |
|--------|------------|------|
| 01_fansign_event | fansign_event | 팬사인회 |
| 02_photo_event | photo_event | 포토회 |
| 03_game_event | game_event | 게임회 |
| 04_bakery_event | bakery_event | 베이커리 이벤트 |

### 스페셜 이벤트 (3종)
| 케이스 | 이벤트 타입 | 설명 |
|--------|------------|------|
| 05_daily_host | daily_host | 일일점장 |
| 06_special_event_gacha | special_event_gacha | 스페셜(가챠) |
| 07_special_event_other | special_event_other | 스페셜(팬미팅) |

### 비대면/영상통화 이벤트 (4종)
| 케이스 | 이벤트 타입 | 설명 |
|--------|------------|------|
| 08_videocall_event | videocall_event | 영상통화 |
| 09_videocall_event_unit | videocall_event_unit | 유닛 영상통화 |
| 10_videocall_event_individual | videocall_event_individual | 개인 영상통화 |
| 11_online_twoshot_event | online_twoshot_event | 온라인 투샷회 |

### 복수 이벤트 조합 (3종)
| 케이스 | 이벤트 구성 | 생성 시트 |
|--------|-----------|----------|
| 12_combo_1_2_and_3 | 1+2부(동일 event_name), 3부 | 2개 시트 |
| 13_combo_1_2_and_3_4 | 1+2부, 3+4부 | 2개 시트 |
| 14_combo_1_2_3_and_4 | 1+2+3부, 4부 | 2개 시트 |

## 동작 방식

1. 템플릿 스프레드시트 복사 → `[UseCase] {케이스명}`
2. `data.json`의 events를 `event_name` 기준으로 그룹화
3. 각 그룹별로 `story-template` 복사 → `{event_title들 조합}`
4. 각 그룹별로 `email-template` 복사 → `Email {event_title들 조합}`
5. 각 시트 렌더링
6. 템플릿 시트 삭제

## 디렉토리 구조

```
use_case/event_sheets/
├── README.md
├── results.json           # run_all.py 실행 결과
├── cases/
│   ├── 01_fansign_event/
│   │   └── data.json
│   ├── 02_photo_event/
│   │   └── data.json
│   └── ... (14개 케이스)
└── scripts/
    ├── run_all.py              # 전체 실행
    ├── verify.py               # 결과 검증
    └── render_event_sheets.py  # 개별 렌더링
```

## 사전 요구사항

- 서비스 계정 JSON: `credentials/mcp-google-sheets-service.json`
- 템플릿 스프레드시트에 서비스 계정 뷰어 권한
- 출력 폴더(`1kZph_2B2f0vxJIHuZnDjDQwT1ZeCc2RX`)에 서비스 계정 편집자 권한
