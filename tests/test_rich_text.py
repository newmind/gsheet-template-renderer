"""Tests for the rich_text module."""

import pytest

from gsheet_template_renderer.rich_text import RichTextProcessor


class TestRichTextProcessor:
    def setup_method(self):
        self.processor = RichTextProcessor()

    def test_no_variables(self):
        text = "Hello World"
        runs = [{"startIndex": 0, "format": {"bold": True}}]
        new_text, new_runs = self.processor.process(text, runs, {})
        assert new_text == "Hello World"
        assert new_runs == runs

    def test_simple_variable(self):
        text = "Hello {{ name }}"
        runs = None
        new_text, new_runs = self.processor.process(text, runs, {"name": "World"})
        assert new_text == "Hello World"
        assert new_runs is None

    def test_variable_with_runs_after(self):
        text = "{{ greeting }} World"
        runs = [
            {"startIndex": 0, "format": {"bold": True}},
            {"startIndex": 15, "format": {"italic": True}},
        ]
        new_text, new_runs = self.processor.process(text, runs, {"greeting": "Hi"})
        assert new_text == "Hi World"
        assert new_runs[0]["startIndex"] == 0
        assert new_runs[1]["startIndex"] == 3

    def test_variable_shortens_text(self):
        text = "{{ long_name }} is here"
        runs = [{"startIndex": 16, "format": {"bold": True}}]
        new_text, new_runs = self.processor.process(text, runs, {"long_name": "A"})
        assert new_text == "A is here"
        assert new_runs[0]["startIndex"] == 2

    def test_variable_lengthens_text(self):
        text = "{{ x }} is here"
        runs = [{"startIndex": 8, "format": {"bold": True}}]
        new_text, new_runs = self.processor.process(text, runs, {"x": "Something Long"})
        assert new_text == "Something Long is here"
        assert new_runs[0]["startIndex"] == 15

    def test_multiple_variables(self):
        text = "{{ a }} and {{ b }}"
        runs = [
            {"startIndex": 0, "format": {"bold": True}},
            {"startIndex": 8, "format": {"italic": True}},
            {"startIndex": 12, "format": {"underline": True}},
        ]
        new_text, new_runs = self.processor.process(text, runs, {"a": "X", "b": "Y"})
        assert new_text == "X and Y"
        assert len(new_runs) == 3

    def test_run_within_variable_placeholder(self):
        text = "{{ name }}"
        runs = [{"startIndex": 3, "format": {"bold": True}}]
        new_text, new_runs = self.processor.process(text, runs, {"name": "Test"})
        assert new_text == "Test"
        assert new_runs[0]["startIndex"] == 0

    def test_empty_content(self):
        new_text, new_runs = self.processor.process("", None, {})
        assert new_text == ""
        assert new_runs is None

    def test_none_context_value(self):
        text = "{{ missing }}"
        new_text, new_runs = self.processor.process(text, None, {})
        assert new_text == "{{ missing }}"

    def test_process_plain_text_helper(self):
        result = self.processor.process_plain_text(
            "Hello {{ name }}!", {"name": "World"}
        )
        assert result == "Hello World!"

    def test_preserves_run_format(self):
        text = "{{ name }} rocks"
        original_format = {"bold": True, "fontSize": 12, "foregroundColor": {"red": 1}}
        runs = [{"startIndex": 0, "format": original_format}]
        new_text, new_runs = self.processor.process(text, runs, {"name": "Test"})
        assert new_runs[0]["format"] == original_format

    def test_filter_invalid_runs(self):
        text = "{{ name }}"
        runs = [{"startIndex": 100, "format": {"bold": True}}]
        new_text, new_runs = self.processor.process(text, runs, {"name": "X"})
        assert new_text == "X"
        assert (
            new_runs is None
            or len([r for r in new_runs if r["startIndex"] < len(new_text)]) == 0
        )
