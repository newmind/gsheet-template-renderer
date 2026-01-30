"""
gsheet_template_renderer - Jinja2-style template renderer for Google Sheets
"""

from .exceptions import (
    TemplateError,
    TemplateSyntaxError,
    TemplateRenderError,
    SheetAPIError,
    AuthenticationError,
    RateLimitError,
)
from .renderer import render_template, LoopContext
from .sheet_client import SheetClient, CellData, SheetData

__version__ = "0.1.0"
__all__ = [
    "render_template",
    "SheetClient",
    "LoopContext",
    "CellData",
    "SheetData",
    "TemplateError",
    "TemplateSyntaxError",
    "TemplateRenderError",
    "SheetAPIError",
    "AuthenticationError",
    "RateLimitError",
]
