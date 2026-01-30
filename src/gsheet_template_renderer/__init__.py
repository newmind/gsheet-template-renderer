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

__version__ = "0.1.0"
__all__ = [
    # Exceptions
    "TemplateError",
    "TemplateSyntaxError",
    "TemplateRenderError",
    "SheetAPIError",
    "AuthenticationError",
    "RateLimitError",
]

# TODO: Add these exports when implemented
# from .renderer import render_template
# from .sheet_client import SheetClient
# __all__ += ["render_template", "SheetClient"]
