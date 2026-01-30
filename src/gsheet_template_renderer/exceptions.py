"""
Custom exceptions for gsheet_template_renderer
"""


class TemplateError(Exception):
    """Base exception for template errors"""

    pass


class TemplateSyntaxError(TemplateError):
    """Raised when template syntax is invalid"""

    def __init__(self, message: str, row: int | None = None, col: int | None = None):
        self.row = row
        self.col = col
        location = ""
        if row is not None:
            location = f" at row {row}"
            if col is not None:
                location += f", col {col}"
        super().__init__(f"{message}{location}")


class TemplateRenderError(TemplateError):
    """Raised when template rendering fails"""

    def __init__(self, message: str, row: int | None = None, col: int | None = None):
        self.row = row
        self.col = col
        location = ""
        if row is not None:
            location = f" at row {row}"
            if col is not None:
                location += f", col {col}"
        super().__init__(f"{message}{location}")


class SheetAPIError(TemplateError):
    """Raised when Google Sheets API call fails"""

    def __init__(self, message: str, status_code: int | None = None):
        self.status_code = status_code
        status = f" (HTTP {status_code})" if status_code else ""
        super().__init__(f"{message}{status}")


class AuthenticationError(TemplateError):
    """Raised when authentication fails"""

    pass


class RateLimitError(SheetAPIError):
    """Raised when API rate limit is exceeded"""

    def __init__(
        self, message: str = "API rate limit exceeded", retry_after: int | None = None
    ):
        self.retry_after = retry_after
        super().__init__(message, status_code=429)
