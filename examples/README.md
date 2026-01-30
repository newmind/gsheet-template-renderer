# gsheet-template-renderer 예제

Google Sheets 템플릿 렌더링 예제 모음입니다.

## 사전 준비

1. 서비스 계정 JSON 파일을 `credentials/mcp-google-sheets-service.json`에 배치
2. 공유 드라이브 폴더 ID 설정 (예제 코드 내 `FOLDER_ID` 변수)

## 예제 파일

### 1. simple_example.py - 기본 사용법

```bash
python examples/simple_example.py
```

**테스트 기능:**
- `{{ variable }}` 변수 치환
- `{% for item in items %}...{% endfor %}` 반복문
- `{% if %}...{% else %}...{% endif %}` 조건문
- `{{ loop.index }}` 루프 변수
- `{{ item.price * item.quantity }}` 산술 연산
- `{# comment #}` 주석 (렌더링 시 제거)

**생성 파일:**
- `simple_template` - 원본 템플릿
- `simple_output_with_discount` - 할인 적용 결과
- `simple_output_no_discount` - 할인 미적용 결과

---

### 2. advanced_example.py - 고급 기능

```bash
python examples/advanced_example.py
```

**테스트 기능:**
- 필터: `default`, `length`, `join`, `upper`, `lower`, `title`, `trim`, `replace`, `round`, `abs`, `int`, `float`, `first`, `last`
- 필터 체이닝: `{{ value|trim|upper }}`
- 삼항 연산자: `{{ 'A' if condition else 'B' }}`
- 논리 연산자: `and`, `or`, `not`
- `in` 연산자: `{% if item in items %}`
- 중첩 데이터 접근: `{{ item.details.category }}`
- `set` 변수 할당: `{% set var = value %}`

**생성 파일:**
- `advanced_template` - 원본 템플릿
- `advanced_output` - 렌더링 결과

---

### 3. include_section_example.py - 섹션 재사용

```bash
python examples/include_section_example.py
```

**테스트 기능:**
- `{# define_section:이름 #}...{# enddefine_section #}` 섹션 정의
- `{% include_section "시트명" "섹션명" %}` 섹션 삽입
- `for` 루프 내에서 `include_section` 사용
- `if` 조건문과 `include_section` 조합
- 섹션 내부에서 `for` 루프 (중첩 데이터 처리)
- 변수로 시트 이름 참조: `{% include_section 변수명 "섹션명" %}`

**생성 파일:**
- `include_section_template` - 원본 템플릿 (메인 + 컴포넌트 시트)
- `include_section_output` - 렌더링 결과

---

### 4. richtext_merge_example.py - Rich Text + 병합 셀

```bash
python examples/richtext_merge_example.py
```

**테스트 기능:**
- Rich Text 서식 보존: 굵게, 색상, 폰트 크기
- Rich Text 내 `{{ variable }}` 치환 후 서식 유지
- 가로 병합 셀: A1:D1, A9:C9
- 세로 병합 셀: A10:A11, A14:A15
- 병합 셀 + 배경색/정렬 서식
- `{% for %}` 루프 내 데이터 처리
- `{% if %}` 조건부 푸터

**생성 파일:**
- `richtext_merge_template` - 원본 템플릿 (Rich Text + 병합 설정)
- `richtext_merge_output` - 렌더링 결과

---

## 생성된 파일 확인

Google Drive 폴더에서 확인:
https://drive.google.com/drive/folders/1kZph_2B2f0vxJIHuZnDjDQwT1ZeCc2RX

## 템플릿 문법 요약

```
변수:        {{ name }}, {{ item.price }}, {{ price * 1.1 }}
반복문:      {% for item in items %}...{% endfor %}
조건문:      {% if cond %}...{% elif cond %}...{% else %}...{% endif %}
변수할당:    {% set var = value %}
주석:        {# 주석 내용 #}
필터:        {{ value|default('N/A') }}, {{ items|length }}
삼항연산:    {{ 'yes' if active else 'no' }}
루프변수:    {{ loop.index }}, {{ loop.first }}, {{ loop.last }}
섹션정의:    {# define_section:이름 #}...{# enddefine_section #}
섹션삽입:    {% include_section "시트명" "섹션명" %}
```
