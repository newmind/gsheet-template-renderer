# gsheet-template-renderer Implementation Plan

## TL;DR

> **Quick Summary**: Implement a full Google Sheets template renderer library that supports the same Jinja2-style syntax as xlsx-template-renderer, adapting the core rendering logic for Google Sheets API while preserving cell formatting, Rich Text, and merged cells.
> 
> **Deliverables**:
> - `sheet_client.py` - Google Sheets API wrapper with authentication
> - `batch_builder.py` - Batch request builder for API optimization
> - `rich_text.py` - Rich Text processing with textFormatRuns
> - `renderer.py` - Main rendering logic
> - `cli.py` - Command-line interface (gsheet-render)
> - `tests/` - Unit and integration tests
> 
> **Estimated Effort**: Large (4-5 days)
> **Parallel Execution**: YES - 3 waves
> **Critical Path**: Task 1 (SheetClient) → Task 4 (Renderer) → Task 6 (CLI)

---

## Context

### Original Request
Implement a full Google Sheets template renderer library (gsheet-template-renderer) that supports the same Jinja2-style syntax as xlsx-template-renderer, with full support for cell formatting, Rich Text, and merged cells.

### Current State
- **Project location**: `/Users/jgkim/src/makestar/ax/gsheet-template-renderer`
- **Reusable modules copied and working**: parser.py, expressions.py, filters.py
- **exceptions.py created**: With API-specific errors (SheetAPIError, AuthenticationError, RateLimitError)
- **pyproject.toml configured**: gspread>=6.0.0, gspread-formatting>=1.1.0, google-auth-oauthlib>=1.0.0

### Research Findings

**From xlsx-template-renderer (patterns to adapt)**:
- `LoopContext` class provides loop metadata: index, index0, first, last, length
- `_process_rows()` recursively handles FOR/IF/SET/INCLUDE_SECTION
- Rich Text handled via CellRichText/TextBlock with per-block variable substitution
- Merged cells tracked via `merges_by_row` dict, prohibits merges crossing control rows
- Error messages displayed in spreadsheet in red bold

**Google Sheets API patterns (from research)**:
- Use `BackOffHTTPClient` for automatic rate limit handling (retries on 429, exponential backoff)
- Batch all updates via `batchUpdate` API - combine values + format + merges in one call
- `textFormatRuns` structure for Rich Text: array of `{startIndex, format}` objects
- **Critical**: Updating cell value erases textFormatRuns - must re-apply in same request
- Use `includeGridData=true` in get request for formats/Rich Text/merges
- API limits: 300 read/min, 100 write/min per project

### Gap Analysis (Metis-style review)

**Guardrails Applied**:
- NO arbitrary Google API scopes - Only spreadsheets scope
- Control statements must be in column A (same as xlsx version)
- MUST preserve original template - Never modify unless in-place mode
- NO synchronous waits - Use BackOffHTTPClient for rate limiting

**Scope Boundaries**:
- IN: All template syntax from xlsx-template-renderer
- IN: Cell formatting preservation (fonts, colors, borders)
- IN: Rich Text preservation with textFormatRuns recalculation
- IN: Merged cell handling (unmerge before clear, re-merge after render)
- IN: INCLUDE_SECTION for cross-sheet templates
- IN: CLI tool (gsheet-render)
- OUT: Google Docs support
- OUT: New template syntax not in xlsx version
- OUT: Real-time collaboration features
- OUT: Streaming large datasets (defer to v2)

---

## Work Objectives

### Core Objective
Port the xlsx-template-renderer's Jinja2-style template rendering capability to Google Sheets, using the Google Sheets API via gspread while preserving all formatting fidelity.

### Concrete Deliverables
- `/Users/jgkim/src/makestar/ax/gsheet-template-renderer/src/gsheet_template_renderer/sheet_client.py`
- `/Users/jgkim/src/makestar/ax/gsheet-template-renderer/src/gsheet_template_renderer/batch_builder.py`
- `/Users/jgkim/src/makestar/ax/gsheet-template-renderer/src/gsheet_template_renderer/rich_text.py`
- `/Users/jgkim/src/makestar/ax/gsheet-template-renderer/src/gsheet_template_renderer/renderer.py`
- `/Users/jgkim/src/makestar/ax/gsheet-template-renderer/src/gsheet_template_renderer/cli.py`
- `/Users/jgkim/src/makestar/ax/gsheet-template-renderer/tests/` directory with unit tests

### Definition of Done
- [ ] All template syntax from xlsx-template-renderer works identically
- [ ] Cell formatting (fonts, colors, borders) is preserved
- [ ] Rich Text formatting within cells is preserved after variable substitution
- [ ] Merged cells are correctly handled in loops
- [ ] `pytest` runs with all tests passing
- [ ] CLI tool `gsheet-render` works with both Service Account and OAuth

### Must Have
- Service Account and OAuth authentication support
- BackOffHTTPClient for rate limit handling
- Batch API optimization (1 read + 1 write per sheet)
- Full Rich Text preservation with index recalculation
- Error messages displayed in red bold (same as xlsx version)

### Must NOT Have (Guardrails)
- **NO arbitrary Python execution** - Expression evaluator is sandboxed (already in expressions.py)
- **NO credentials stored in code** - File-based or environment-based only
- **NO new template syntax** - Parity with xlsx-template-renderer only
- **NO modification of template spreadsheet** - Copy before render (unless explicit in-place)
- **NO over-abstraction** - Keep it simple, don't create unnecessary layers
- **NO excessive API calls** - Maximum 2 calls per sheet (1 read, 1 batch write)

---

## Verification Strategy (MANDATORY)

### Test Decision
- **Infrastructure exists**: NO (tests directory doesn't exist yet)
- **User wants tests**: YES (Tests-after approach per module list)
- **Framework**: pytest (already in dev dependencies)

### Test Setup Task
Task 7 will create test infrastructure and initial tests.

### Automated Verification (for non-test acceptance)

Each TODO includes automated verification procedures:

| Type | Verification Method |
|------|-------------------|
| Module imports | `python -c "from gsheet_template_renderer import X"` |
| CLI | `gsheet-render --help` exits 0, shows usage |
| Unit tests | `pytest tests/test_X.py -v` |
| Integration (mock) | `pytest tests/test_integration.py -v` (with mocked API) |

---

## Execution Strategy

### Parallel Execution Waves

```
Wave 1 (Start Immediately):
├── Task 1: SheetClient implementation [no dependencies]
├── Task 2: BatchBuilder implementation [no dependencies]  
└── Task 3: RichTextProcessor implementation [no dependencies]

Wave 2 (After Wave 1):
├── Task 4: Renderer implementation [depends: 1, 2, 3]
└── Task 5: __init__.py exports [depends: 1, 4]

Wave 3 (After Wave 2):
├── Task 6: CLI implementation [depends: 4]
└── Task 7: Test suite [depends: 1, 2, 3, 4, 6]

Critical Path: Task 1 → Task 4 → Task 6
Parallel Speedup: ~40% faster than sequential
```

### Dependency Matrix

| Task | Depends On | Blocks | Can Parallelize With |
|------|------------|--------|---------------------|
| 1 (SheetClient) | None | 4, 5, 7 | 2, 3 |
| 2 (BatchBuilder) | None | 4, 7 | 1, 3 |
| 3 (RichTextProcessor) | None | 4, 7 | 1, 2 |
| 4 (Renderer) | 1, 2, 3 | 5, 6, 7 | None |
| 5 (__init__.py) | 1, 4 | 7 | 6 |
| 6 (CLI) | 4 | 7 | 5 |
| 7 (Tests) | 1, 2, 3, 4, 6 | None | None (final) |

### Agent Dispatch Summary

| Wave | Tasks | Recommended Dispatch |
|------|-------|---------------------|
| 1 | 1, 2, 3 | 3 parallel agents (quick category) |
| 2 | 4, 5 | 2 parallel agents (ultrabrain for 4, quick for 5) |
| 3 | 6, 7 | 2 parallel agents (quick category) |

---

## TODOs

### Wave 1 (Start Immediately - No Dependencies)

---

- [ ] 1. Implement SheetClient (sheet_client.py)

  **What to do**:
  - Create `SheetClient` class with Google Sheets API wrapper
  - Implement `from_service_account(credentials_path: str) -> SheetClient` class method
  - Implement `from_oauth(token_path: str) -> SheetClient` class method
  - Implement `get_sheet_with_formatting(spreadsheet_id: str, sheet_name: str) -> SheetData`
    - Fetch values, formats, textFormatRuns, and merges in single API call
    - Use `includeGridData=true` parameter
    - Return structured `SheetData` dataclass
  - Implement `batch_update(spreadsheet_id: str, requests: List[dict]) -> None`
  - Use `BackOffHTTPClient` for rate limit handling
  - Define `SheetData` dataclass to hold grid data

  **Must NOT do**:
  - Store credentials in code
  - Add scopes beyond spreadsheets
  - Create synchronous wait loops for rate limiting

  **Recommended Agent Profile**:
  - **Category**: `quick`
    - Reason: Single module implementation with clear API boundaries
  - **Skills**: None required
    - gspread patterns are well-documented, no special skill needed
  - **Skills Evaluated but Omitted**:
    - `xlsx`: Not relevant - this is Google Sheets, not Excel

  **Parallelization**:
  - **Can Run In Parallel**: YES
  - **Parallel Group**: Wave 1 (with Tasks 2, 3)
  - **Blocks**: Tasks 4, 5, 7
  - **Blocked By**: None (can start immediately)

  **References**:

  **Pattern References**:
  - `/Users/jgkim/src/makestar/ax/gsheet-template-renderer/src/gsheet_template_renderer/exceptions.py` - Use SheetAPIError, AuthenticationError, RateLimitError for error handling

  **API/Type References**:
  - gspread authentication: `gspread.service_account(filename, http_client=BackOffHTTPClient)`
  - gspread OAuth: `gspread.oauth(credentials_filename, authorized_user_filename)`
  - BackOffHTTPClient: `from gspread.http_client import BackOffHTTPClient`
  - Spreadsheet get with grid data: `spreadsheet.fetch_sheet_metadata(params={'includeGridData': 'true'})`

  **Documentation References**:
  - gspread auth docs: https://docs.gspread.org/en/latest/oauth2.html
  - Google Sheets API get: https://developers.google.com/sheets/api/reference/rest/v4/spreadsheets/get

  **WHY Each Reference Matters**:
  - exceptions.py: Provides the custom exception classes to raise on API errors
  - gspread patterns: BackOffHTTPClient handles 429 errors automatically with exponential backoff

  **Acceptance Criteria**:

  ```bash
  # Agent runs:
  cd /Users/jgkim/src/makestar/ax/gsheet-template-renderer
  python -c "from gsheet_template_renderer.sheet_client import SheetClient, SheetData; print('Import OK')"
  # Assert: Output is "Import OK"
  # Assert: Exit code 0
  
  # Verify class methods exist:
  python -c "from gsheet_template_renderer.sheet_client import SheetClient; print(hasattr(SheetClient, 'from_service_account'), hasattr(SheetClient, 'from_oauth'))"
  # Assert: Output is "True True"
  ```

  **Evidence to Capture:**
  - [ ] Terminal output from import verification
  - [ ] Class structure showing all required methods

  **Commit**: YES
  - Message: `feat(sheet_client): add Google Sheets API wrapper with auth`
  - Files: `src/gsheet_template_renderer/sheet_client.py`
  - Pre-commit: `python -c "from gsheet_template_renderer.sheet_client import SheetClient"`

---

- [ ] 2. Implement BatchBuilder (batch_builder.py)

  **What to do**:
  - Create `BatchBuilder` class for constructing batchUpdate requests
  - Implement `add_values(sheet_id: int, start_row: int, start_col: int, values: List[List[Any]]) -> None`
  - Implement `add_format(sheet_id: int, start_row: int, end_row: int, start_col: int, end_col: int, cell_format: dict) -> None`
  - Implement `add_rich_text(sheet_id: int, row: int, col: int, text: str, runs: List[dict]) -> None`
  - Implement `add_merge(sheet_id: int, start_row: int, end_row: int, start_col: int, end_col: int) -> None`
  - Implement `add_unmerge(sheet_id: int, start_row: int, end_row: int, start_col: int, end_col: int) -> None`
  - Implement `add_delete_rows(sheet_id: int, start_row: int, end_row: int) -> None`
  - Implement `build() -> dict` - returns the complete batchUpdate request body
  - Implement `clear() -> None` - reset the builder for reuse
  - All indices are 0-based internally, converted to API format in build()

  **Must NOT do**:
  - Execute API calls (builder only - execution is in SheetClient)
  - Create invalid API request structures
  - Mix 0-based and 1-based indices

  **Recommended Agent Profile**:
  - **Category**: `quick`
    - Reason: Builder pattern implementation, straightforward data structure manipulation
  - **Skills**: None required
  - **Skills Evaluated but Omitted**:
    - None applicable

  **Parallelization**:
  - **Can Run In Parallel**: YES
  - **Parallel Group**: Wave 1 (with Tasks 1, 3)
  - **Blocks**: Tasks 4, 7
  - **Blocked By**: None (can start immediately)

  **References**:

  **API/Type References**:
  - batchUpdate structure: https://developers.google.com/sheets/api/reference/rest/v4/spreadsheets/batchUpdate
  - updateCells request: `{"updateCells": {"range": {...}, "rows": [...], "fields": "..."}}`
  - mergeCells request: `{"mergeCells": {"range": {...}, "mergeType": "MERGE_ALL"}}`
  - unmergeCells request: `{"unmergeCells": {"range": {...}}}`
  - GridRange structure: `{"sheetId": int, "startRowIndex": int, "endRowIndex": int, "startColumnIndex": int, "endColumnIndex": int}`

  **Documentation References**:
  - `/Users/jgkim/src/makestar/ax/gsheet-template-renderer/docs/PLAN.md:line 148-166` - BatchBuilder design spec

  **WHY Each Reference Matters**:
  - PLAN.md: Contains the original design specification for BatchBuilder
  - API docs: Exact structure for each request type is critical for API compatibility

  **Acceptance Criteria**:

  ```bash
  # Agent runs:
  cd /Users/jgkim/src/makestar/ax/gsheet-template-renderer
  python -c "
from gsheet_template_renderer.batch_builder import BatchBuilder
bb = BatchBuilder()
bb.add_values(0, 0, 0, [['Hello', 'World']])
bb.add_merge(0, 0, 1, 0, 1)
result = bb.build()
print('requests' in result and len(result['requests']) == 2)
"
  # Assert: Output is "True"
  # Assert: Exit code 0
  ```

  **Evidence to Capture:**
  - [ ] Terminal output showing correct request structure
  - [ ] build() returns valid batchUpdate body

  **Commit**: YES
  - Message: `feat(batch_builder): add batchUpdate request builder`
  - Files: `src/gsheet_template_renderer/batch_builder.py`
  - Pre-commit: `python -c "from gsheet_template_renderer.batch_builder import BatchBuilder"`

---

- [ ] 3. Implement RichTextProcessor (rich_text.py)

  **What to do**:
  - Create `RichTextProcessor` class for Rich Text variable substitution
  - Implement `process(content: str, runs: List[dict], context: Dict[str, Any]) -> Tuple[str, List[dict]]`
    - Substitute variables in content while recalculating textFormatRuns indices
    - Handle variable length changes (shorter/longer replacements)
    - Preserve formatting spans correctly across substitutions
  - Implement `_recalculate_indices(original_text: str, new_text: str, runs: List[dict], substitutions: List[Tuple[int, int, str]]) -> List[dict]`
    - Given list of (start, end, replacement) substitutions, adjust run indices
  - Use parser.py's `extract_variables()` and `substitute_variables()` functions
  - Use expressions.py's `evaluate_expression()` for variable evaluation

  **Must NOT do**:
  - Modify the original runs list (create new list)
  - Lose formatting spans during substitution
  - Create overlapping or invalid run indices

  **Recommended Agent Profile**:
  - **Category**: `ultrabrain`
    - Reason: Complex index recalculation algorithm, tricky edge cases
  - **Skills**: None required
    - Core algorithm is custom, no external skill needed
  - **Skills Evaluated but Omitted**:
    - None applicable

  **Parallelization**:
  - **Can Run In Parallel**: YES
  - **Parallel Group**: Wave 1 (with Tasks 1, 2)
  - **Blocks**: Tasks 4, 7
  - **Blocked By**: None (can start immediately)

  **References**:

  **Pattern References**:
  - `/Users/jgkim/src/makestar/ax/xlsx-template-renderer/src/xlsx_template_renderer/renderer.py:555-606` - `_process_rich_text_value()` function shows the xlsx approach to Rich Text substitution with TextBlock iteration

  **API/Type References**:
  - `/Users/jgkim/src/makestar/ax/gsheet-template-renderer/src/gsheet_template_renderer/parser.py:212-223` - `extract_variables()` function
  - `/Users/jgkim/src/makestar/ax/gsheet-template-renderer/src/gsheet_template_renderer/parser.py:226-250` - `substitute_variables()` function
  - `/Users/jgkim/src/makestar/ax/gsheet-template-renderer/src/gsheet_template_renderer/expressions.py` - `evaluate_expression()` function

  **Documentation References**:
  - textFormatRuns structure: `[{"startIndex": int, "format": {"bold": bool, ...}}, ...]`
  - Each run applies from startIndex until the next run's startIndex

  **WHY Each Reference Matters**:
  - xlsx renderer.py: Shows the pattern for iterating Rich Text parts and preserving fonts
  - parser.py functions: Reuse existing variable extraction and substitution logic
  - textFormatRuns: Understanding the index-based format is critical for correct recalculation

  **Acceptance Criteria**:

  ```bash
  # Agent runs:
  cd /Users/jgkim/src/makestar/ax/gsheet-template-renderer
  python -c "
from gsheet_template_renderer.rich_text import RichTextProcessor
processor = RichTextProcessor()
# 'Hello {{ name }}!' with 'name' = 'World'
# Original: 'Hello {{ name }}!' (18 chars)
# After: 'Hello World!' (12 chars)
runs = [{'startIndex': 0, 'format': {'bold': True}}, {'startIndex': 6, 'format': {'bold': False}}]
new_text, new_runs = processor.process('Hello {{ name }}!', runs, {'name': 'World'})
print(new_text == 'Hello World!')
print(new_runs[0]['startIndex'] == 0)  # Bold still starts at 0
print(new_runs[1]['startIndex'] == 6)   # Non-bold still at 6 (after 'Hello ')
"
  # Assert: All outputs are "True"
  ```

  **Evidence to Capture:**
  - [ ] Correct text substitution
  - [ ] Correct index recalculation after substitution

  **Commit**: YES
  - Message: `feat(rich_text): add RichTextProcessor with index recalculation`
  - Files: `src/gsheet_template_renderer/rich_text.py`
  - Pre-commit: `python -c "from gsheet_template_renderer.rich_text import RichTextProcessor"`

---

### Wave 2 (After Wave 1)

---

- [ ] 4. Implement Renderer (renderer.py)

  **What to do**:
  - Create `LoopContext` class (same as xlsx version)
    - Attributes: index, index0, first, last, length
  - Create `render_template()` function as main entry point
    ```python
    def render_template(
        client: SheetClient,
        spreadsheet_id: str,
        data: Dict[str, Any],
        sheets: Optional[List[str]] = None,
        output_spreadsheet_id: Optional[str] = None
    ) -> None
    ```
  - Implement `_render_sheet(client, spreadsheet, sheet_data, data) -> None`
    - Adapt from xlsx-template-renderer's `_render_sheet()`
    - Use BatchBuilder to collect all changes
    - Execute batch update at the end
  - Implement `_process_rows()` - adapt from xlsx version
    - Handle FOR loops with LoopContext
    - Handle IF/ELIF/ELSE conditions
    - Handle SET statements
    - Handle INCLUDE_SECTION
    - Handle variable substitution (including Rich Text via RichTextProcessor)
  - Implement `_collect_merge_info()` - validate no merges cross control rows
  - Implement `_process_row_variables()` - substitute variables in cells
  - Implement helper functions: `_find_matching_end()`, `_find_if_branches()`, etc.
  - Display error messages in red bold (same as xlsx version)

  **Must NOT do**:
  - Execute multiple API calls per sheet (batch everything)
  - Allow merges to cross control statement rows
  - Modify template spreadsheet (copy first if needed)
  - Skip Rich Text processing

  **Recommended Agent Profile**:
  - **Category**: `ultrabrain`
    - Reason: Core rendering logic, complex recursive algorithm, many edge cases
  - **Skills**: None required
    - Core algorithm is adaptation of existing code
  - **Skills Evaluated but Omitted**:
    - None applicable

  **Parallelization**:
  - **Can Run In Parallel**: NO
  - **Parallel Group**: Wave 2 (sequential after Wave 1)
  - **Blocks**: Tasks 5, 6, 7
  - **Blocked By**: Tasks 1, 2, 3

  **References**:

  **Pattern References**:
  - `/Users/jgkim/src/makestar/ax/xlsx-template-renderer/src/xlsx_template_renderer/renderer.py:32-52` - LoopContext class to copy exactly
  - `/Users/jgkim/src/makestar/ax/xlsx-template-renderer/src/xlsx_template_renderer/renderer.py:263-484` - `_process_rows()` function - core algorithm to adapt
  - `/Users/jgkim/src/makestar/ax/xlsx-template-renderer/src/xlsx_template_renderer/renderer.py:174-232` - `_collect_merge_info()` merge validation pattern
  - `/Users/jgkim/src/makestar/ax/xlsx-template-renderer/src/xlsx_template_renderer/renderer.py:513-552` - `_process_row_variables()` for variable substitution
  - `/Users/jgkim/src/makestar/ax/xlsx-template-renderer/src/xlsx_template_renderer/renderer.py:800-826` - `_create_error_row()` for error display pattern

  **API/Type References**:
  - `/Users/jgkim/src/makestar/ax/gsheet-template-renderer/src/gsheet_template_renderer/sheet_client.py` - SheetClient and SheetData (from Task 1)
  - `/Users/jgkim/src/makestar/ax/gsheet-template-renderer/src/gsheet_template_renderer/batch_builder.py` - BatchBuilder (from Task 2)
  - `/Users/jgkim/src/makestar/ax/gsheet-template-renderer/src/gsheet_template_renderer/rich_text.py` - RichTextProcessor (from Task 3)
  - `/Users/jgkim/src/makestar/ax/gsheet-template-renderer/src/gsheet_template_renderer/parser.py` - parse_cell, is_control_statement, Token, TokenType
  - `/Users/jgkim/src/makestar/ax/gsheet-template-renderer/src/gsheet_template_renderer/expressions.py` - evaluate_expression, resolve_path

  **Documentation References**:
  - `/Users/jgkim/src/makestar/ax/gsheet-template-renderer/docs/PLAN.md:212-231` - Rendering flow diagram

  **WHY Each Reference Matters**:
  - xlsx renderer.py: The core algorithm to adapt - critical to understand the recursive structure
  - parser.py/expressions.py: Reused as-is for template parsing and expression evaluation
  - SheetClient/BatchBuilder/RichTextProcessor: Dependencies from Wave 1 tasks

  **Acceptance Criteria**:

  ```bash
  # Agent runs:
  cd /Users/jgkim/src/makestar/ax/gsheet-template-renderer
  python -c "
from gsheet_template_renderer.renderer import render_template, LoopContext
from gsheet_template_renderer.renderer import _process_rows

# Test LoopContext
lc = LoopContext(0, 3)
print(lc.index == 1 and lc.index0 == 0 and lc.first == True and lc.last == False and lc.length == 3)

# Test render_template import
print(callable(render_template))
"
  # Assert: All outputs are "True"
  # Assert: Exit code 0
  ```

  **Evidence to Capture:**
  - [ ] LoopContext works identically to xlsx version
  - [ ] render_template function is callable
  - [ ] _process_rows handles basic FOR/IF/SET patterns

  **Commit**: YES
  - Message: `feat(renderer): add main rendering logic with FOR/IF/SET support`
  - Files: `src/gsheet_template_renderer/renderer.py`
  - Pre-commit: `python -c "from gsheet_template_renderer.renderer import render_template, LoopContext"`

---

- [ ] 5. Update __init__.py Exports

  **What to do**:
  - Export `SheetClient` from sheet_client.py
  - Export `render_template` from renderer.py
  - Export `LoopContext` from renderer.py (for advanced users)
  - Keep existing exception exports
  - Update `__all__` list

  **Must NOT do**:
  - Export internal functions (underscore-prefixed)
  - Remove existing exception exports

  **Recommended Agent Profile**:
  - **Category**: `quick`
    - Reason: Simple file edit, minimal logic
  - **Skills**: None required
  - **Skills Evaluated but Omitted**:
    - None applicable

  **Parallelization**:
  - **Can Run In Parallel**: YES
  - **Parallel Group**: Wave 2 (with Task 6, after Task 4)
  - **Blocks**: Task 7
  - **Blocked By**: Tasks 1, 4

  **References**:

  **Pattern References**:
  - `/Users/jgkim/src/makestar/ax/xlsx-template-renderer/src/xlsx_template_renderer/__init__.py` - Export pattern to follow

  **API/Type References**:
  - `/Users/jgkim/src/makestar/ax/gsheet-template-renderer/src/gsheet_template_renderer/__init__.py` - Current file to update

  **WHY Each Reference Matters**:
  - xlsx __init__.py: Shows the standard export pattern for the library
  - Current __init__.py: Base to extend with new exports

  **Acceptance Criteria**:

  ```bash
  # Agent runs:
  cd /Users/jgkim/src/makestar/ax/gsheet-template-renderer
  python -c "
from gsheet_template_renderer import SheetClient, render_template, LoopContext
from gsheet_template_renderer import TemplateError, TemplateSyntaxError, SheetAPIError
print('All exports OK')
"
  # Assert: Output is "All exports OK"
  # Assert: Exit code 0
  ```

  **Evidence to Capture:**
  - [ ] All public API can be imported from package root

  **Commit**: YES (groups with Task 6)
  - Message: `feat: update public API exports`
  - Files: `src/gsheet_template_renderer/__init__.py`
  - Pre-commit: `python -c "from gsheet_template_renderer import SheetClient, render_template"`

---

### Wave 3 (After Wave 2)

---

- [ ] 6. Implement CLI (cli.py)

  **What to do**:
  - Create `main()` function as entry point for `gsheet-render` command
  - Arguments:
    - `SPREADSHEET_ID` (positional, required) - Template spreadsheet ID
    - `DATA_FILE` (positional, required) - JSON data file path
    - `--credentials`, `-c` (optional) - Path to credentials.json (default: ./credentials.json)
    - `--sheets`, `-s` (optional, multiple) - Specific sheet names to render
    - `--output`, `-o` (optional) - Output spreadsheet ID (if not provided, render in-place)
    - `--oauth` (flag) - Use OAuth instead of Service Account
    - `--version`, `-v` (flag) - Show version
  - Use argparse for argument parsing
  - Load JSON data from file
  - Initialize SheetClient with appropriate auth method
  - Call render_template()
  - Handle errors gracefully with user-friendly messages

  **Must NOT do**:
  - Require interactive input during execution
  - Store credentials or tokens in output
  - Continue on fatal errors (should exit with non-zero code)

  **Recommended Agent Profile**:
  - **Category**: `quick`
    - Reason: Standard CLI implementation with argparse
  - **Skills**: None required
  - **Skills Evaluated but Omitted**:
    - None applicable

  **Parallelization**:
  - **Can Run In Parallel**: YES
  - **Parallel Group**: Wave 3 (with Task 7, after Task 4)
  - **Blocks**: Task 7
  - **Blocked By**: Task 4

  **References**:

  **Pattern References**:
  - `/Users/jgkim/src/makestar/ax/xlsx-template-renderer/src/xlsx_template_renderer/cli.py` - CLI pattern to follow (if exists, otherwise use standard argparse)

  **API/Type References**:
  - `/Users/jgkim/src/makestar/ax/gsheet-template-renderer/pyproject.toml:36` - Entry point definition: `gsheet-render = "gsheet_template_renderer.cli:main"`

  **Documentation References**:
  - `/Users/jgkim/src/makestar/ax/gsheet-template-renderer/docs/PLAN.md:302-313` - CLI usage spec

  **WHY Each Reference Matters**:
  - xlsx cli.py: Pattern for CLI structure
  - pyproject.toml: Confirms entry point name and function
  - PLAN.md: Original CLI specification

  **Acceptance Criteria**:

  ```bash
  # Agent runs:
  cd /Users/jgkim/src/makestar/ax/gsheet-template-renderer
  
  # Test help output
  python -m gsheet_template_renderer.cli --help
  # Assert: Exit code 0
  # Assert: Shows usage with SPREADSHEET_ID, DATA_FILE, --credentials, --sheets, --output, --oauth
  
  # Test version
  python -m gsheet_template_renderer.cli --version
  # Assert: Exit code 0
  # Assert: Shows version number
  ```

  **Evidence to Capture:**
  - [ ] --help shows all arguments
  - [ ] --version shows correct version

  **Commit**: YES (groups with Task 5)
  - Message: `feat(cli): add gsheet-render command`
  - Files: `src/gsheet_template_renderer/cli.py`
  - Pre-commit: `python -m gsheet_template_renderer.cli --help`

---

- [ ] 7. Implement Test Suite

  **What to do**:
  - Create `tests/` directory
  - Create `tests/__init__.py`
  - Create `tests/conftest.py` with common fixtures
  - Create `tests/test_sheet_client.py` - Unit tests for SheetClient (with mocked API)
  - Create `tests/test_batch_builder.py` - Unit tests for BatchBuilder
  - Create `tests/test_rich_text.py` - Unit tests for RichTextProcessor
  - Create `tests/test_renderer.py` - Unit tests for renderer functions
  - Create `tests/test_cli.py` - CLI argument parsing tests
  - Use `unittest.mock` to mock Google Sheets API calls
  - Test edge cases:
    - Empty data
    - Missing variables
    - Nested loops
    - Rich Text with multiple substitutions
    - Merged cells in loops (should error)

  **Must NOT do**:
  - Make actual API calls in unit tests
  - Require real credentials for tests
  - Skip edge case testing

  **Recommended Agent Profile**:
  - **Category**: `quick`
    - Reason: Standard pytest test writing
  - **Skills**: None required
  - **Skills Evaluated but Omitted**:
    - None applicable

  **Parallelization**:
  - **Can Run In Parallel**: NO
  - **Parallel Group**: Wave 3 (final task)
  - **Blocks**: None (final)
  - **Blocked By**: Tasks 1, 2, 3, 4, 6

  **References**:

  **Pattern References**:
  - `/Users/jgkim/src/makestar/ax/xlsx-template-renderer/tests/test_renderer.py` - Test patterns to follow
  - `/Users/jgkim/src/makestar/ax/xlsx-template-renderer/tests/test_parser.py` - Parser test patterns
  - `/Users/jgkim/src/makestar/ax/xlsx-template-renderer/tests/test_expressions.py` - Expression test patterns

  **API/Type References**:
  - `/Users/jgkim/src/makestar/ax/gsheet-template-renderer/pyproject.toml:45-48` - pytest configuration

  **WHY Each Reference Matters**:
  - xlsx test files: Test patterns and edge cases already identified
  - pyproject.toml: pytest configuration to use

  **Acceptance Criteria**:

  ```bash
  # Agent runs:
  cd /Users/jgkim/src/makestar/ax/gsheet-template-renderer
  
  # Run all tests
  pytest tests/ -v
  # Assert: Exit code 0
  # Assert: All tests pass
  
  # Check coverage
  pytest tests/ --cov=gsheet_template_renderer --cov-report=term-missing
  # Assert: Coverage report shows reasonable coverage (>60%)
  ```

  **Evidence to Capture:**
  - [ ] pytest runs successfully
  - [ ] All tests pass
  - [ ] Coverage report generated

  **Commit**: YES
  - Message: `test: add unit tests for all modules`
  - Files: `tests/`
  - Pre-commit: `pytest tests/ -v`

---

## Commit Strategy

| After Task | Message | Files | Verification |
|------------|---------|-------|--------------|
| 1 | `feat(sheet_client): add Google Sheets API wrapper with auth` | sheet_client.py | import test |
| 2 | `feat(batch_builder): add batchUpdate request builder` | batch_builder.py | import test |
| 3 | `feat(rich_text): add RichTextProcessor with index recalculation` | rich_text.py | import test |
| 4 | `feat(renderer): add main rendering logic with FOR/IF/SET support` | renderer.py | import test |
| 5+6 | `feat: add CLI and update public API exports` | __init__.py, cli.py | --help test |
| 7 | `test: add unit tests for all modules` | tests/ | pytest |

---

## Success Criteria

### Verification Commands
```bash
# All imports work
python -c "from gsheet_template_renderer import SheetClient, render_template"

# CLI works
gsheet-render --help

# Tests pass
pytest tests/ -v

# Coverage check
pytest tests/ --cov=gsheet_template_renderer
```

### Final Checklist
- [ ] All "Must Have" items present (see Work Objectives)
- [ ] All "Must NOT Have" items absent (see Guardrails)
- [ ] All tests pass
- [ ] CLI tool works with --help
- [ ] Module can be imported from package root
