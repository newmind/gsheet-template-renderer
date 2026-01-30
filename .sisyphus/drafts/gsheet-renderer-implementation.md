# Draft: gsheet-template-renderer Implementation

## Requirements (confirmed)
- Implement full Google Sheets template renderer library (gsheet-template-renderer)
- Same Jinja2-style syntax as xlsx-template-renderer
- Preserve cell formatting, Rich Text, and merged cells

## Project Context
- **Location**: /Users/jgkim/src/makestar/ax/gsheet-template-renderer
- **Reusable modules copied**: parser.py, expressions.py, filters.py (working)
- **exceptions.py**: Created with API-specific errors (SheetAPIError, AuthenticationError, RateLimitError)
- **pyproject.toml**: Configured with gspread>=6.0.0, gspread-formatting>=1.1.0

## Modules to Implement (per user request)
1. **sheet_client.py** - Google Sheets API wrapper
2. **batch_builder.py** - Batch request builder  
3. **rich_text.py** - Rich Text processing
4. **renderer.py** - Main rendering logic
5. **cli.py** - Command line interface
6. **tests/** - Test suite

## Technical Decisions
- Reuse parser.py, expressions.py, filters.py from xlsx-template-renderer
- Adapt _process_rows() logic from xlsx-template-renderer/renderer.py
- Use gspread with BackOffHTTPClient for rate limit handling
- Use gspread-formatting for Rich Text access

## Research Findings
### From xlsx-template-renderer exploration:
- LoopContext class provides loop metadata (index, index0, first, last, length)
- _process_rows() recursively handles FOR/IF/SET/INCLUDE_SECTION
- Rich Text handled via CellRichText/TextBlock with per-block variable substitution
- Merged cells tracked via merges_by_row dict, prohibits merges crossing control rows
- Style copied as dict with font, fill, border, alignment, etc.

### Key Adaptations Needed:
- Replace openpyxl IO with gspread/Sheets API
- CellRichText/TextBlock -> textFormatRuns
- ws.merge_cells -> batchUpdate mergeCells request
- Style dicts -> CellFormat dicts

## Open Questions
- Test infrastructure setup needed?
- TDD or tests-after approach?
- What level of Rich Text support (full preservation or basic)?
- Include error message output to spreadsheet (like xlsx version)?

## Scope Boundaries
- INCLUDE: All template syntax from xlsx-template-renderer
- INCLUDE: Cell formatting preservation
- INCLUDE: Rich Text preservation
- INCLUDE: Merged cell handling
- INCLUDE: CLI tool
- INCLUDE: Unit and integration tests
- EXCLUDE: (TBD - need to confirm with user)
