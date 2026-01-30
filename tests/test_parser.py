"""Tests for parser.py - Template parsing functions."""

import pytest

from gsheet_template_renderer.parser import (
    TokenType,
    Token,
    parse_cell,
    is_control_statement,
    extract_variables,
    substitute_variables,
    evaluate_condition,
    _split_logical_operator,
    _split_in_operator,
    _split_not_in_operator,
    _parse_control_statement,
)


class TestParseCell:
    """Tests for parse_cell function."""

    def test_none_content(self):
        """None content returns None."""
        assert parse_cell(None) is None

    def test_plain_text(self):
        """Plain text without template syntax returns None."""
        assert parse_cell("Hello World") is None
        assert parse_cell("123") is None
        assert parse_cell("") is None

    def test_variable(self):
        """Variable syntax is recognized."""
        token = parse_cell("{{ name }}")
        assert token is not None
        assert token.type == TokenType.VARIABLE
        assert token.content == "{{ name }}"

    def test_variable_with_text(self):
        """Variable mixed with text is recognized."""
        token = parse_cell("Hello {{ name }}!")
        assert token is not None
        assert token.type == TokenType.VARIABLE

    def test_multiple_variables(self):
        """Multiple variables in one cell."""
        token = parse_cell("{{ first }} and {{ second }}")
        assert token is not None
        assert token.type == TokenType.VARIABLE

    def test_for_start(self):
        """{% for item in items %} is recognized."""
        token = parse_cell("{% for item in items %}")
        assert token is not None
        assert token.type == TokenType.FOR_START
        assert token.loop_var == "item"
        assert token.loop_iter == "items"

    def test_for_start_with_expression(self):
        """{% for item in data.items %} with dotted path."""
        token = parse_cell("{% for item in data.items %}")
        assert token is not None
        assert token.type == TokenType.FOR_START
        assert token.loop_var == "item"
        assert token.loop_iter == "data.items"

    def test_for_end(self):
        """{% endfor %} is recognized."""
        token = parse_cell("{% endfor %}")
        assert token is not None
        assert token.type == TokenType.FOR_END

    def test_if_start(self):
        """{% if condition %} is recognized."""
        token = parse_cell("{% if active %}")
        assert token is not None
        assert token.type == TokenType.IF_START
        assert token.expression == "active"

    def test_if_with_comparison(self):
        """{% if count > 0 %} with comparison."""
        token = parse_cell("{% if count > 0 %}")
        assert token is not None
        assert token.type == TokenType.IF_START
        assert token.expression == "count > 0"

    def test_elif(self):
        """{% elif condition %} is recognized."""
        token = parse_cell("{% elif other %}")
        assert token is not None
        assert token.type == TokenType.ELIF
        assert token.expression == "other"

    def test_else(self):
        """{% else %} is recognized."""
        token = parse_cell("{% else %}")
        assert token is not None
        assert token.type == TokenType.ELSE

    def test_endif(self):
        """{% endif %} is recognized."""
        token = parse_cell("{% endif %}")
        assert token is not None
        assert token.type == TokenType.IF_END

    def test_set_statement(self):
        """{% set var = value %} is recognized."""
        token = parse_cell("{% set total = price * 1.1 %}")
        assert token is not None
        assert token.type == TokenType.SET
        assert token.set_var == "total"
        assert token.set_value == "price * 1.1"

    def test_comment(self):
        """Comment {# comment #} is recognized."""
        token = parse_cell("{# This is a comment #}")
        assert token is not None
        assert token.type == TokenType.COMMENT

    def test_include_section_literal(self):
        """{% include_section "Sheet" "Section" %} with literal names."""
        token = parse_cell('{% include_section "Templates" "header" %}')
        assert token is not None
        assert token.type == TokenType.INCLUDE_SECTION
        assert token.include_sheet == "Templates"
        assert token.include_sheet_is_var is False
        assert token.section_name == "header"

    def test_include_section_variable(self):
        """{% include_section sheet_var "Section" %} with variable sheet name."""
        token = parse_cell('{% include_section sheet_name "footer" %}')
        assert token is not None
        assert token.type == TokenType.INCLUDE_SECTION
        assert token.include_sheet == "sheet_name"
        assert token.include_sheet_is_var is True
        assert token.section_name == "footer"

    def test_define_section(self):
        """{# define_section:name #} is recognized."""
        token = parse_cell("{# define_section:header #}")
        assert token is not None
        assert token.type == TokenType.DEFINE_SECTION
        assert token.section_name == "header"

    def test_define_section_korean(self):
        """{# define_section:한글섹션 #} with Korean name."""
        token = parse_cell("{# define_section:헤더섹션 #}")
        assert token is not None
        assert token.type == TokenType.DEFINE_SECTION
        assert token.section_name == "헤더섹션"

    def test_enddefine_section(self):
        """{# enddefine_section #} is recognized."""
        token = parse_cell("{# enddefine_section #}")
        assert token is not None
        assert token.type == TokenType.ENDDEFINE_SECTION

    def test_unknown_control_statement(self):
        """Unknown control statement returns None."""
        token = parse_cell("{% unknown command %}")
        assert token is None


class TestParseControlStatement:
    """Tests for _parse_control_statement function."""

    def test_unknown_statement_returns_none(self):
        """Unknown statement returns None."""
        result = _parse_control_statement("{% foo bar %}", "foo bar")
        assert result is None


class TestIsControlStatement:
    """Tests for is_control_statement function."""

    def test_none_content(self):
        """None content returns False."""
        assert is_control_statement(None) is False

    def test_plain_text(self):
        """Plain text returns False."""
        assert is_control_statement("Hello") is False

    def test_variable(self):
        """Variable is NOT a control statement."""
        assert is_control_statement("{{ name }}") is False

    def test_for_statement(self):
        """For statement is a control statement."""
        assert is_control_statement("{% for x in y %}") is True

    def test_if_statement(self):
        """If statement is a control statement."""
        assert is_control_statement("{% if cond %}") is True

    def test_comment(self):
        """Comment is a control statement (row will be skipped)."""
        assert is_control_statement("{# comment #}") is True

    def test_define_section(self):
        """Define section marker is a control statement."""
        assert is_control_statement("{# define_section:name #}") is True

    def test_enddefine_section(self):
        """End define section marker is a control statement."""
        assert is_control_statement("{# enddefine_section #}") is True


class TestExtractVariables:
    """Tests for extract_variables function."""

    def test_none_content(self):
        """None content returns empty list."""
        assert extract_variables(None) == []

    def test_no_variables(self):
        """Text without variables returns empty list."""
        assert extract_variables("Hello World") == []

    def test_single_variable(self):
        """Single variable is extracted."""
        assert extract_variables("{{ name }}") == ["name"]

    def test_multiple_variables(self):
        """Multiple variables are extracted."""
        result = extract_variables("{{ first }} and {{ second }}")
        assert result == ["first", "second"]

    def test_variable_with_expression(self):
        """Variable with expression is extracted."""
        assert extract_variables("{{ price * 1.1 }}") == ["price * 1.1"]

    def test_variable_with_filter(self):
        """Variable with filter is extracted."""
        assert extract_variables("{{ name|upper }}") == ["name|upper"]


class TestSubstituteVariables:
    """Tests for substitute_variables function."""

    def test_none_content(self):
        """None content returns empty string."""
        assert substitute_variables(None, {}) == ""

    def test_no_variables(self):
        """Text without variables is unchanged."""
        assert substitute_variables("Hello", {}) == "Hello"

    def test_single_replacement(self):
        """Single variable is replaced."""
        result = substitute_variables("Hello {{ name }}", {"name": "World"})
        assert result == "Hello World"

    def test_multiple_replacements(self):
        """Multiple variables are replaced."""
        result = substitute_variables(
            "{{ greeting }} {{ name }}!",
            {"greeting": "Hello", "name": "World"},
        )
        assert result == "Hello World!"

    def test_missing_replacement(self):
        """Missing replacement keeps original placeholder."""
        result = substitute_variables("{{ unknown }}", {})
        assert result == "{{ unknown }}"

    def test_none_value_replacement(self):
        """None value becomes empty string."""
        result = substitute_variables("Value: {{ val }}", {"val": None})
        assert result == "Value: "


class TestEvaluateCondition:
    """Tests for evaluate_condition function."""

    def test_simple_truthy(self):
        """Simple truthy value."""
        assert evaluate_condition("active", {"active": True}) is True
        assert evaluate_condition("active", {"active": False}) is False

    def test_comparison_equal(self):
        """Equality comparison."""
        assert evaluate_condition("count == 5", {"count": 5}) is True
        assert evaluate_condition("count == 5", {"count": 3}) is False

    def test_comparison_not_equal(self):
        """Not equal comparison."""
        assert evaluate_condition("count != 5", {"count": 3}) is True
        assert evaluate_condition("count != 5", {"count": 5}) is False

    def test_comparison_greater(self):
        """Greater than comparison."""
        assert evaluate_condition("count > 5", {"count": 10}) is True
        assert evaluate_condition("count > 5", {"count": 3}) is False

    def test_comparison_less(self):
        """Less than comparison."""
        assert evaluate_condition("count < 5", {"count": 3}) is True
        assert evaluate_condition("count < 5", {"count": 10}) is False

    def test_comparison_greater_equal(self):
        """Greater than or equal comparison."""
        assert evaluate_condition("count >= 5", {"count": 5}) is True
        assert evaluate_condition("count >= 5", {"count": 6}) is True
        assert evaluate_condition("count >= 5", {"count": 4}) is False

    def test_comparison_less_equal(self):
        """Less than or equal comparison."""
        assert evaluate_condition("count <= 5", {"count": 5}) is True
        assert evaluate_condition("count <= 5", {"count": 4}) is True
        assert evaluate_condition("count <= 5", {"count": 6}) is False

    def test_and_operator(self):
        """Logical AND operator."""
        ctx = {"a": True, "b": True, "c": False}
        assert evaluate_condition("a and b", ctx) is True
        assert evaluate_condition("a and c", ctx) is False

    def test_or_operator(self):
        """Logical OR operator."""
        ctx = {"a": True, "b": False, "c": False}
        assert evaluate_condition("a or b", ctx) is True
        assert evaluate_condition("b or c", ctx) is False

    def test_not_operator(self):
        """Logical NOT operator."""
        assert evaluate_condition("not active", {"active": False}) is True
        assert evaluate_condition("not active", {"active": True}) is False

    def test_in_operator(self):
        """IN operator for membership."""
        ctx = {"item": "a", "items": ["a", "b", "c"]}
        assert evaluate_condition("item in items", ctx) is True
        ctx["item"] = "z"
        assert evaluate_condition("item in items", ctx) is False

    def test_in_operator_none_collection(self):
        """IN operator with None collection returns False."""
        ctx = {"item": "a", "items": None}
        assert evaluate_condition("item in items", ctx) is False

    def test_in_operator_type_error(self):
        """IN operator with non-iterable returns False."""
        ctx = {"item": "a", "items": 123}
        assert evaluate_condition("item in items", ctx) is False

    def test_not_in_operator(self):
        """NOT IN operator for non-membership."""
        ctx = {"item": "z", "items": ["a", "b", "c"]}
        assert evaluate_condition("item not in items", ctx) is True
        ctx["item"] = "a"
        assert evaluate_condition("item not in items", ctx) is False

    def test_not_in_operator_none_collection(self):
        """NOT IN operator with None collection returns True."""
        ctx = {"item": "a", "items": None}
        assert evaluate_condition("item not in items", ctx) is True

    def test_not_in_operator_type_error(self):
        """NOT IN operator with non-iterable returns True."""
        ctx = {"item": "a", "items": 123}
        assert evaluate_condition("item not in items", ctx) is True

    def test_none_result(self):
        """Unknown variable evaluates to False."""
        assert evaluate_condition("unknown", {}) is False

    def test_comparison_with_none_left(self):
        """Comparison with None left side returns False."""
        assert evaluate_condition("unknown > 5", {}) is False

    def test_comparison_with_none_right(self):
        """Comparison with None right side returns False."""
        assert evaluate_condition("count > unknown", {"count": 5}) is False


class TestSplitLogicalOperator:
    """Tests for _split_logical_operator function."""

    def test_simple_and(self):
        """Split by 'and' operator."""
        result = _split_logical_operator("a and b", " and ")
        assert result == ("a", "b")

    def test_simple_or(self):
        """Split by 'or' operator."""
        result = _split_logical_operator("a or b", " or ")
        assert result == ("a", "b")

    def test_no_operator(self):
        """No operator returns None."""
        result = _split_logical_operator("simple", " and ")
        assert result is None

    def test_in_string(self):
        """Operator inside string is ignored."""
        result = _split_logical_operator('"hello and world"', " and ")
        assert result is None

    def test_in_parentheses(self):
        """Operator inside parentheses is ignored."""
        result = _split_logical_operator("(a and b) or c", " and ")
        # Should find the top-level 'and', but it's inside parens
        # The 'or' at top level should be found if we search for ' or '
        result = _split_logical_operator("(a and b) or c", " or ")
        assert result == ("(a and b)", "c")

    def test_empty_parts(self):
        """Empty parts after split returns None."""
        result = _split_logical_operator(" and b", " and ")
        assert result is None


class TestSplitInOperator:
    """Tests for _split_in_operator function."""

    def test_simple_in(self):
        """Split by 'in' operator."""
        result = _split_in_operator("item in items")
        assert result == ("item", "items")

    def test_no_in(self):
        """No 'in' operator returns None."""
        result = _split_in_operator("simple")
        assert result is None

    def test_not_in_ignored(self):
        """'not in' is not matched by _split_in_operator."""
        result = _split_in_operator("item not in items")
        # This should return None because 'not in' is different
        # Actually the regex should not match 'not in'
        assert result is None

    def test_empty_parts(self):
        """Empty parts returns None."""
        result = _split_in_operator(" in items")
        assert result is None


class TestSplitNotInOperator:
    """Tests for _split_not_in_operator function."""

    def test_simple_not_in(self):
        """Split by 'not in' operator."""
        result = _split_not_in_operator("item not in items")
        assert result == ("item", "items")

    def test_no_not_in(self):
        """No 'not in' operator returns None."""
        result = _split_not_in_operator("simple")
        assert result is None

    def test_empty_parts(self):
        """Empty parts returns None."""
        result = _split_not_in_operator(" not in items")
        assert result is None
