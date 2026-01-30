"""Tests for the exceptions module."""

import pytest
from gsheet_template_renderer.exceptions import (
    TemplateError,
    TemplateSyntaxError,
    TemplateRenderError,
    SheetAPIError,
    AuthenticationError,
    RateLimitError,
)


class TestTemplateError:
    def test_basic_error(self):
        error = TemplateError("Test error")
        assert str(error) == "Test error"

    def test_inheritance(self):
        error = TemplateError("Test")
        assert isinstance(error, Exception)


class TestTemplateSyntaxError:
    def test_message_only(self):
        error = TemplateSyntaxError("Invalid syntax")
        assert str(error) == "Invalid syntax"
        assert error.row is None
        assert error.col is None

    def test_with_row(self):
        error = TemplateSyntaxError("Invalid syntax", row=5)
        assert str(error) == "Invalid syntax at row 5"
        assert error.row == 5
        assert error.col is None

    def test_with_row_and_col(self):
        error = TemplateSyntaxError("Invalid syntax", row=5, col=3)
        assert str(error) == "Invalid syntax at row 5, col 3"
        assert error.row == 5
        assert error.col == 3

    def test_inheritance(self):
        error = TemplateSyntaxError("Test")
        assert isinstance(error, TemplateError)


class TestTemplateRenderError:
    def test_message_only(self):
        error = TemplateRenderError("Render failed")
        assert str(error) == "Render failed"
        assert error.row is None
        assert error.col is None

    def test_with_row(self):
        error = TemplateRenderError("Render failed", row=10)
        assert str(error) == "Render failed at row 10"
        assert error.row == 10

    def test_with_row_and_col(self):
        error = TemplateRenderError("Render failed", row=10, col=2)
        assert str(error) == "Render failed at row 10, col 2"
        assert error.row == 10
        assert error.col == 2

    def test_inheritance(self):
        error = TemplateRenderError("Test")
        assert isinstance(error, TemplateError)


class TestSheetAPIError:
    def test_message_only(self):
        error = SheetAPIError("API call failed")
        assert str(error) == "API call failed"
        assert error.status_code is None

    def test_with_status_code(self):
        error = SheetAPIError("Not found", status_code=404)
        assert str(error) == "Not found (HTTP 404)"
        assert error.status_code == 404

    def test_inheritance(self):
        error = SheetAPIError("Test")
        assert isinstance(error, TemplateError)


class TestAuthenticationError:
    def test_basic_error(self):
        error = AuthenticationError("Auth failed")
        assert str(error) == "Auth failed"

    def test_inheritance(self):
        error = AuthenticationError("Test")
        assert isinstance(error, TemplateError)


class TestRateLimitError:
    def test_default_message(self):
        error = RateLimitError()
        assert str(error) == "API rate limit exceeded (HTTP 429)"
        assert error.status_code == 429
        assert error.retry_after is None

    def test_custom_message(self):
        error = RateLimitError("Too many requests")
        assert "Too many requests" in str(error)

    def test_with_retry_after(self):
        error = RateLimitError(retry_after=60)
        assert error.retry_after == 60
        assert error.status_code == 429

    def test_inheritance(self):
        error = RateLimitError()
        assert isinstance(error, SheetAPIError)
        assert isinstance(error, TemplateError)
