# AGENTS.md

Guidelines for AI coding agents working in this repository.

## Project Overview

**gsheet-template-renderer** - Python library for rendering Jinja2-style templates in Google Sheets. Supports variables, loops, conditionals, filters, and preserves cell formatting including Rich Text.

## Quick Reference

```bash
# Install
pip install -e ".[dev]"

# Tests
pytest                                              # all tests
pytest tests/test_filters.py                        # single file
pytest tests/test_filters.py::TestFilterDefault     # single class
pytest tests/test_filters.py::TestFilterDefault::test_none_value  # single test
pytest --cov=src/gsheet_template_renderer           # with coverage

# Type checking
pyright src/
```

## Project Structure

```
src/gsheet_template_renderer/   # Main package (src layout)
├── renderer.py                 # Main rendering logic
├── sheet_client.py             # Google Sheets API wrapper
├── parser.py                   # Template syntax parsing
├── expressions.py              # Expression evaluation
├── filters.py                  # Filter functions
├── rich_text.py                # Rich Text processing
├── batch_builder.py            # Batch API request builder
├── exceptions.py               # Custom exceptions
└── cli.py                      # CLI interface
tests/test_*.py                 # One test file per module
```

## Code Style

### Python Version & Syntax
- **Minimum**: Python 3.10
- Modern syntax: `dict[str, Any]` not `Dict`, `X | None` not `Optional[X]`

### Imports
```python
# Order: stdlib -> third-party -> local (relative imports)
import re
from dataclasses import dataclass

import gspread

from .exceptions import TemplateError
```

### Type Hints & Docstrings
```python
def process_cell(content: str, context: dict[str, Any]) -> str | None:
    """Process a single cell's content."""
```

Module-level docstrings required. Function docstrings for public APIs with usage examples.

### Classes
- Dataclasses for data containers
- Regular classes for behavior-heavy components
- Private attributes prefixed with `_`

### Naming
- Functions/variables: `snake_case`
- Classes: `PascalCase`
- Constants: `UPPER_SNAKE_CASE`

### Error Handling

Custom exception hierarchy:
```python
from .exceptions import TemplateSyntaxError, SheetAPIError

raise TemplateSyntaxError("Invalid syntax", row=5, col=2)
raise SheetAPIError("API failed", status_code=404)
```

Hierarchy: `TemplateError` (base) -> `TemplateSyntaxError`, `TemplateRenderError`, `SheetAPIError` -> `RateLimitError`, `AuthenticationError`

## Testing

```python
class TestFilterDefault:
    """Tests for default filter."""

    def test_none_value(self):
        """None value returns default."""
        assert filter_default(None, "N/A") == "N/A"
```

- One test file per source module
- Pytest classes to group related tests
- Test edge cases: None, empty, zero, negative

## Key Patterns

### API Rate Limiting
```python
gc = gspread.service_account(filename=path, http_client=BackOffHTTPClient)
```

### Batch Operations
```python
builder = BatchRequestBuilder(sheet_id)
builder.update_cell(row, col, value, format)
client.batch_update(spreadsheet_id, builder.build())
```

### Safe Expression Evaluation
```python
from .expressions import evaluate_expression
result = evaluate_expression("price * 1.1", context)  # AST-based, no eval()
```

## Common Tasks

### Adding a New Filter
1. Add function in `filters.py` with `@register_filter` decorator
2. Add tests in `tests/test_filters.py`

### Adding a New Exception
1. Add class in `exceptions.py` inheriting from appropriate base
2. Include context in `__init__` (row, col, status_code)

### Modifying Template Syntax
1. Update patterns in `parser.py`
2. Add `TokenType` if needed
3. Handle in `renderer.py`
4. Add tests

## Important Notes

- **Credentials**: Never commit. All `.json` files gitignored (except package.json)
- **Rich Text**: Lost on cell value update - must save and reapply formatting
- **Merge Cells**: Control statements cannot span merged cells
- **Control Statements**: Must be in empty rows, column A only

## Dependencies

Runtime: `gspread>=6.0.0`, `gspread-formatting>=1.1.0`, `google-auth-oauthlib>=1.0.0`
Dev: `pytest>=7.0.0`, `pytest-cov>=4.0.0`, `pyright>=1.1.0`
