"""Tests for the renderer module."""

import pytest

from gsheet_template_renderer.renderer import (
    LoopContext,
    RenderContext,
    _process_rows,
    _process_row_variables,
    _find_matching_end,
    _find_if_branches,
    _find_section_in_rows,
    _build_cell_updates,
)
from gsheet_template_renderer.parser import TokenType


def make_row(*values):
    """Helper to create row data from values."""
    return [{"value": v, "format": None, "text_format_runs": None} for v in values]


def make_rows(*rows):
    """Helper to create rows data from multiple rows."""
    return [make_row(*r) if isinstance(r, (list, tuple)) else make_row(r) for r in rows]


class TestLoopContext:
    def test_first_item(self):
        ctx = LoopContext(0, 3)
        assert ctx.index == 1
        assert ctx.index0 == 0
        assert ctx.first is True
        assert ctx.last is False
        assert ctx.length == 3

    def test_middle_item(self):
        ctx = LoopContext(1, 3)
        assert ctx.index == 2
        assert ctx.index0 == 1
        assert ctx.first is False
        assert ctx.last is False

    def test_last_item(self):
        ctx = LoopContext(2, 3)
        assert ctx.index == 3
        assert ctx.index0 == 2
        assert ctx.first is False
        assert ctx.last is True

    def test_single_item(self):
        ctx = LoopContext(0, 1)
        assert ctx.first is True
        assert ctx.last is True


class TestProcessRowVariables:
    def test_simple_variable(self):
        row = make_row("{{ name }}")
        result = _process_row_variables(row, {"name": "World"})
        assert result[0]["value"] == "World"

    def test_multiple_variables(self):
        row = make_row("Hello {{ name }}, price: {{ price }}")
        result = _process_row_variables(row, {"name": "User", "price": 100})
        assert result[0]["value"] == "Hello User, price: 100"

    def test_type_preservation_int(self):
        row = make_row("{{ value }}")
        result = _process_row_variables(row, {"value": 42})
        assert result[0]["value"] == 42
        assert isinstance(result[0]["value"], int)

    def test_type_preservation_float(self):
        row = make_row("{{ value }}")
        result = _process_row_variables(row, {"value": 3.14})
        assert result[0]["value"] == 3.14
        assert isinstance(result[0]["value"], float)

    def test_type_preservation_bool(self):
        row = make_row("{{ value }}")
        result = _process_row_variables(row, {"value": True})
        assert result[0]["value"] is True

    def test_nested_access(self):
        row = make_row("{{ user.name }}")
        result = _process_row_variables(row, {"user": {"name": "Alice"}})
        assert result[0]["value"] == "Alice"

    def test_expression(self):
        row = make_row("{{ price * 1.1 }}")
        result = _process_row_variables(row, {"price": 100})
        assert abs(result[0]["value"] - 110.0) < 0.0001

    def test_filter_default(self):
        row = make_row("{{ missing|default('N/A') }}")
        result = _process_row_variables(row, {})
        assert result[0]["value"] == "N/A"

    def test_filter_length(self):
        row = make_row("{{ items|length }}")
        result = _process_row_variables(row, {"items": [1, 2, 3]})
        assert result[0]["value"] == 3

    def test_ternary(self):
        row = make_row("{{ 'yes' if active else 'no' }}")
        result = _process_row_variables(row, {"active": True})
        assert result[0]["value"] == "yes"

        result = _process_row_variables(row, {"active": False})
        assert result[0]["value"] == "no"

    def test_none_value(self):
        row = make_row(None)
        result = _process_row_variables(row, {})
        assert result[0]["value"] is None

    def test_preserves_format(self):
        row = [{"value": "{{ x }}", "format": {"bold": True}, "text_format_runs": None}]
        result = _process_row_variables(row, {"x": "test"})
        assert result[0]["format"] == {"bold": True}


class TestProcessRows:
    def test_simple_rows(self):
        rows = make_rows(["Hello"], ["World"])
        output, merges = _process_rows(rows, {})
        assert len(output) == 2
        assert output[0][0]["value"] == "Hello"
        assert output[1][0]["value"] == "World"

    def test_variable_substitution(self):
        rows = make_rows(["{{ name }}"])
        output, _ = _process_rows(rows, {"name": "Test"})
        assert output[0][0]["value"] == "Test"

    def test_for_loop(self):
        rows = make_rows(
            ["{% for item in items %}"],
            ["{{ item }}"],
            ["{% endfor %}"],
        )
        output, _ = _process_rows(rows, {"items": ["A", "B", "C"]})
        assert len(output) == 3
        assert output[0][0]["value"] == "A"
        assert output[1][0]["value"] == "B"
        assert output[2][0]["value"] == "C"

    def test_for_loop_empty(self):
        rows = make_rows(
            ["{% for item in items %}"],
            ["{{ item }}"],
            ["{% endfor %}"],
        )
        output, _ = _process_rows(rows, {"items": []})
        assert len(output) == 0

    def test_for_loop_with_object(self):
        rows = make_rows(
            ["{% for item in items %}"],
            ["{{ item.name }}", "{{ item.price }}"],
            ["{% endfor %}"],
        )
        output, _ = _process_rows(
            rows,
            {"items": [{"name": "A", "price": 100}, {"name": "B", "price": 200}]},
        )
        assert len(output) == 2
        assert output[0][0]["value"] == "A"
        assert output[0][1]["value"] == 100
        assert output[1][0]["value"] == "B"
        assert output[1][1]["value"] == 200

    def test_loop_variables(self):
        rows = make_rows(
            ["{% for item in items %}"],
            ["{{ loop.index }}", "{{ loop.first }}", "{{ loop.last }}"],
            ["{% endfor %}"],
        )
        output, _ = _process_rows(rows, {"items": ["a", "b"]})
        assert output[0][0]["value"] == 1
        assert output[0][1]["value"] is True
        assert output[0][2]["value"] is False
        assert output[1][0]["value"] == 2
        assert output[1][1]["value"] is False
        assert output[1][2]["value"] is True

    def test_if_true(self):
        rows = make_rows(
            ["{% if show %}"],
            ["Visible"],
            ["{% endif %}"],
        )
        output, _ = _process_rows(rows, {"show": True})
        assert len(output) == 1
        assert output[0][0]["value"] == "Visible"

    def test_if_false(self):
        rows = make_rows(
            ["{% if show %}"],
            ["Visible"],
            ["{% endif %}"],
        )
        output, _ = _process_rows(rows, {"show": False})
        assert len(output) == 0

    def test_if_else(self):
        rows = make_rows(
            ["{% if show %}"],
            ["True branch"],
            ["{% else %}"],
            ["False branch"],
            ["{% endif %}"],
        )
        output, _ = _process_rows(rows, {"show": True})
        assert len(output) == 1
        assert output[0][0]["value"] == "True branch"

        output, _ = _process_rows(rows, {"show": False})
        assert len(output) == 1
        assert output[0][0]["value"] == "False branch"

    def test_if_elif_else(self):
        rows = make_rows(
            ["{% if level == 1 %}"],
            ["Level 1"],
            ["{% elif level == 2 %}"],
            ["Level 2"],
            ["{% else %}"],
            ["Other"],
            ["{% endif %}"],
        )
        output, _ = _process_rows(rows, {"level": 1})
        assert output[0][0]["value"] == "Level 1"

        output, _ = _process_rows(rows, {"level": 2})
        assert output[0][0]["value"] == "Level 2"

        output, _ = _process_rows(rows, {"level": 3})
        assert output[0][0]["value"] == "Other"

    def test_set_statement(self):
        rows = make_rows(
            ["{% set total = price * 2 %}"],
            ["{{ total }}"],
        )
        output, _ = _process_rows(rows, {"price": 50})
        assert len(output) == 1
        assert output[0][0]["value"] == 100

    def test_comment_skipped(self):
        rows = make_rows(
            ["Hello"],
            ["{# This is a comment #}"],
            ["World"],
        )
        output, _ = _process_rows(rows, {})
        assert len(output) == 2
        assert output[0][0]["value"] == "Hello"
        assert output[1][0]["value"] == "World"

    def test_nested_for_loops(self):
        rows = make_rows(
            ["{% for outer in outers %}"],
            ["{% for inner in inners %}"],
            ["{{ outer }}-{{ inner }}"],
            ["{% endfor %}"],
            ["{% endfor %}"],
        )
        output, _ = _process_rows(rows, {"outers": ["A", "B"], "inners": [1, 2]})
        assert len(output) == 4
        assert output[0][0]["value"] == "A-1"
        assert output[1][0]["value"] == "A-2"
        assert output[2][0]["value"] == "B-1"
        assert output[3][0]["value"] == "B-2"


class TestFindMatchingEnd:
    def test_simple_for(self):
        rows = make_rows(
            ["{% for item in items %}"],
            ["{{ item }}"],
            ["{% endfor %}"],
        )
        end_idx = _find_matching_end(rows, 0, TokenType.FOR_START, TokenType.FOR_END)
        assert end_idx == 2

    def test_nested_for(self):
        rows = make_rows(
            ["{% for outer in outers %}"],
            ["{% for inner in inners %}"],
            ["{{ inner }}"],
            ["{% endfor %}"],
            ["{% endfor %}"],
        )
        end_idx = _find_matching_end(rows, 0, TokenType.FOR_START, TokenType.FOR_END)
        assert end_idx == 4

        end_idx = _find_matching_end(rows, 1, TokenType.FOR_START, TokenType.FOR_END)
        assert end_idx == 3


class TestFindIfBranches:
    def test_simple_if(self):
        rows = make_rows(
            ["{% if cond %}"],
            ["Body"],
            ["{% endif %}"],
        )
        end_idx, branches = _find_if_branches(rows, 0)
        assert end_idx == 2
        assert len(branches) == 1
        assert branches[0] == ("if", "cond", 1, 2)

    def test_if_else(self):
        rows = make_rows(
            ["{% if cond %}"],
            ["True"],
            ["{% else %}"],
            ["False"],
            ["{% endif %}"],
        )
        end_idx, branches = _find_if_branches(rows, 0)
        assert end_idx == 4
        assert len(branches) == 2
        assert branches[0] == ("if", "cond", 1, 2)
        assert branches[1] == ("else", "", 3, 4)

    def test_if_elif_else(self):
        rows = make_rows(
            ["{% if a %}"],
            ["A"],
            ["{% elif b %}"],
            ["B"],
            ["{% else %}"],
            ["C"],
            ["{% endif %}"],
        )
        end_idx, branches = _find_if_branches(rows, 0)
        assert end_idx == 6
        assert len(branches) == 3
        assert branches[0] == ("if", "a", 1, 2)
        assert branches[1] == ("elif", "b", 3, 4)
        assert branches[2] == ("else", "", 5, 6)


class TestBuildCellUpdates:
    def test_string_value(self):
        rows = [[{"value": "Hello", "format": None, "text_format_runs": None}]]
        result = _build_cell_updates(rows)
        assert result[0][0]["userEnteredValue"] == {"stringValue": "Hello"}

    def test_number_value(self):
        rows = [[{"value": 42, "format": None, "text_format_runs": None}]]
        result = _build_cell_updates(rows)
        assert result[0][0]["userEnteredValue"] == {"numberValue": 42}

    def test_bool_value(self):
        rows = [[{"value": True, "format": None, "text_format_runs": None}]]
        result = _build_cell_updates(rows)
        assert result[0][0]["userEnteredValue"] == {"boolValue": True}

    def test_formula_value(self):
        rows = [[{"value": "=SUM(A1:A10)", "format": None, "text_format_runs": None}]]
        result = _build_cell_updates(rows)
        assert result[0][0]["userEnteredValue"] == {"formulaValue": "=SUM(A1:A10)"}

    def test_none_value(self):
        rows = [[{"value": None, "format": None, "text_format_runs": None}]]
        result = _build_cell_updates(rows)
        assert result[0][0]["userEnteredValue"] == {}

    def test_with_format(self):
        rows = [[{"value": "Test", "format": {"bold": True}, "text_format_runs": None}]]
        result = _build_cell_updates(rows)
        assert result[0][0]["userEnteredFormat"] == {"bold": True}

    def test_with_rich_text(self):
        runs = [{"startIndex": 0, "format": {"bold": True}}]
        rows = [[{"value": "Bold text", "format": None, "text_format_runs": runs}]]
        result = _build_cell_updates(rows)
        assert result[0][0]["textFormatRuns"] == runs


class TestFindSectionInRows:
    def test_find_section(self):
        rows = make_rows(
            ["Header"],
            ["{# define_section:mysection #}"],
            ["Section content 1"],
            ["Section content 2"],
            ["{# enddefine_section #}"],
            ["Footer"],
        )
        section_rows, error = _find_section_in_rows(rows, "mysection")
        assert error is None
        assert len(section_rows) == 2
        assert section_rows[0][0]["value"] == "Section content 1"
        assert section_rows[1][0]["value"] == "Section content 2"

    def test_section_not_found(self):
        rows = make_rows(["No section here"])
        section_rows, error = _find_section_in_rows(rows, "missing")
        assert error is not None
        assert "define_section marker not found" in error
        assert len(section_rows) == 0

    def test_missing_end_marker(self):
        rows = make_rows(
            ["{# define_section:incomplete #}"],
            ["Content"],
        )
        section_rows, error = _find_section_in_rows(rows, "incomplete")
        assert error is not None
        assert "enddefine_section marker not found" in error

    def test_empty_section(self):
        rows = make_rows(
            ["{# define_section:empty #}"],
            ["{# enddefine_section #}"],
        )
        section_rows, error = _find_section_in_rows(rows, "empty")
        assert error is None
        assert len(section_rows) == 0


class TestIncludeSection:
    def test_include_section_with_render_context(self):
        main_rows = make_rows(
            ["Before"],
            ['{% include_section "SectionSheet" "header" %}'],
            ["After"],
        )
        section_sheet_rows = make_rows(
            ["{# define_section:header #}"],
            ["Header Row 1"],
            ["Header Row 2"],
            ["{# enddefine_section #}"],
        )
        render_ctx = RenderContext(sheet_cache={"SectionSheet": section_sheet_rows})
        output, _ = _process_rows(main_rows, {}, render_ctx)
        assert len(output) == 4
        assert output[0][0]["value"] == "Before"
        assert output[1][0]["value"] == "Header Row 1"
        assert output[2][0]["value"] == "Header Row 2"
        assert output[3][0]["value"] == "After"

    def test_include_section_with_variables(self):
        main_rows = make_rows(
            ['{% include_section "DataSheet" "item_row" %}'],
        )
        section_rows = make_rows(
            ["{# define_section:item_row #}"],
            ["{{ name }}", "{{ price }}"],
            ["{# enddefine_section #}"],
        )
        render_ctx = RenderContext(sheet_cache={"DataSheet": section_rows})
        output, _ = _process_rows(
            main_rows, {"name": "Product", "price": 100}, render_ctx
        )
        assert len(output) == 1
        assert output[0][0]["value"] == "Product"
        assert output[0][1]["value"] == 100

    def test_include_section_sheet_not_found(self):
        main_rows = make_rows(
            ['{% include_section "NonExistent" "section" %}'],
        )
        render_ctx = RenderContext(sheet_cache={})
        output, _ = _process_rows(main_rows, {}, render_ctx)
        assert len(output) == 2
        assert "[ERROR]" in output[1][0]["value"]

    def test_include_section_section_not_found(self):
        main_rows = make_rows(
            ['{% include_section "Sheet1" "missing" %}'],
        )
        render_ctx = RenderContext(sheet_cache={"Sheet1": make_rows(["No sections"])})
        output, _ = _process_rows(main_rows, {}, render_ctx)
        assert len(output) == 2
        assert "[ERROR]" in output[1][0]["value"]

    def test_include_section_variable_sheet_name(self):
        main_rows = make_rows(
            ['{% include_section sheet_var "data" %}'],
        )
        target_rows = make_rows(
            ["{# define_section:data #}"],
            ["Dynamic content"],
            ["{# enddefine_section #}"],
        )
        render_ctx = RenderContext(sheet_cache={"DynamicSheet": target_rows})
        output, _ = _process_rows(main_rows, {"sheet_var": "DynamicSheet"}, render_ctx)
        assert len(output) == 1
        assert output[0][0]["value"] == "Dynamic content"

    def test_include_section_in_loop(self):
        main_rows = make_rows(
            ["{% for item in items %}"],
            ['{% include_section "Templates" "row_template" %}'],
            ["{% endfor %}"],
        )
        template_rows = make_rows(
            ["{# define_section:row_template #}"],
            ["{{ item.name }}"],
            ["{# enddefine_section #}"],
        )
        render_ctx = RenderContext(sheet_cache={"Templates": template_rows})
        output, _ = _process_rows(
            main_rows,
            {"items": [{"name": "A"}, {"name": "B"}, {"name": "C"}]},
            render_ctx,
        )
        assert len(output) == 3
        assert output[0][0]["value"] == "A"
        assert output[1][0]["value"] == "B"
        assert output[2][0]["value"] == "C"
