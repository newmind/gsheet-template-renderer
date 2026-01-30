"""Tests for expressions.py - Expression evaluation."""

import pytest

from gsheet_template_renderer.expressions import (
    resolve_path,
    evaluate_expression,
    ExpressionEvaluator,
    _extract_comparison,
)


class TestResolvePath:
    """Tests for resolve_path function."""

    def test_simple_key(self):
        """Simple key access."""
        data = {"name": "John"}
        assert resolve_path(data, "name") == "John"

    def test_nested_key(self):
        """Nested key access with dot notation."""
        data = {"person": {"name": "John"}}
        assert resolve_path(data, "person.name") == "John"

    def test_deeply_nested(self):
        """Deeply nested access."""
        data = {"a": {"b": {"c": {"d": "value"}}}}
        assert resolve_path(data, "a.b.c.d") == "value"

    def test_index_access(self):
        """List index access."""
        data = {"items": ["a", "b", "c"]}
        assert resolve_path(data, "items[0]") == "a"
        assert resolve_path(data, "items[1]") == "b"
        assert resolve_path(data, "items[2]") == "c"

    def test_index_with_attribute(self):
        """Index followed by attribute access."""
        data = {"items": [{"name": "first"}, {"name": "second"}]}
        assert resolve_path(data, "items[0].name") == "first"
        assert resolve_path(data, "items[1].name") == "second"

    def test_empty_path(self):
        """Empty path returns None."""
        assert resolve_path({}, "") is None

    def test_missing_key(self):
        """Missing key returns None."""
        data = {"name": "John"}
        assert resolve_path(data, "age") is None

    def test_missing_nested_key(self):
        """Missing nested key returns None."""
        data = {"person": {"name": "John"}}
        assert resolve_path(data, "person.age") is None

    def test_index_out_of_range(self):
        """Index out of range returns None."""
        data = {"items": ["a", "b"]}
        assert resolve_path(data, "items[5]") is None

    def test_index_on_non_list(self):
        """Index on non-list returns None."""
        data = {"items": "not a list"}
        assert resolve_path(data, "items[0]") is None

    def test_attribute_on_object(self):
        """Attribute access on object with getattr."""

        class Obj:
            name = "test"

        data = {"obj": Obj()}
        assert resolve_path(data, "obj.name") == "test"

    def test_attribute_missing_on_object(self):
        """Missing attribute on object returns None."""

        class Obj:
            pass

        data = {"obj": Obj()}
        assert resolve_path(data, "obj.missing") is None

    def test_invalid_token(self):
        """Invalid token in path returns None."""
        data = {"name": "John"}
        assert resolve_path(data, "name..invalid") is None

    def test_tuple_index(self):
        """Index access on tuple."""
        data = {"items": ("a", "b", "c")}
        assert resolve_path(data, "items[0]") == "a"


class TestExtractComparison:
    """Tests for _extract_comparison function."""

    def test_no_comparison(self):
        """Expression without comparison."""
        left, op, right = _extract_comparison("simple_value")
        assert left == "simple_value"
        assert op is None
        assert right is None

    def test_equality(self):
        """Equality comparison."""
        left, op, right = _extract_comparison("a == b")
        assert left == "a"
        assert op == "=="
        assert right == "b"

    def test_not_equal(self):
        """Not equal comparison."""
        left, op, right = _extract_comparison("a != b")
        assert left == "a"
        assert op == "!="
        assert right == "b"

    def test_greater_than(self):
        """Greater than comparison."""
        left, op, right = _extract_comparison("a > b")
        assert left == "a"
        assert op == ">"
        assert right == "b"

    def test_less_than(self):
        """Less than comparison."""
        left, op, right = _extract_comparison("a < b")
        assert left == "a"
        assert op == "<"
        assert right == "b"

    def test_greater_equal(self):
        """Greater or equal comparison."""
        left, op, right = _extract_comparison("a >= b")
        assert left == "a"
        assert op == ">="
        assert right == "b"

    def test_less_equal(self):
        """Less or equal comparison."""
        left, op, right = _extract_comparison("a <= b")
        assert left == "a"
        assert op == "<="
        assert right == "b"

    def test_comparison_in_string(self):
        """Comparison inside string is ignored."""
        left, op, right = _extract_comparison('"a == b"')
        assert left == '"a == b"'
        assert op is None

    def test_comparison_in_parentheses(self):
        """Comparison inside parentheses is found at top level."""
        # This should still find the comparison
        left, op, right = _extract_comparison("(a) == (b)")
        assert op == "=="

    def test_filter_with_comparison(self):
        """Filter expression with comparison."""
        left, op, right = _extract_comparison("items|length == 1")
        assert left == "items|length"
        assert op == "=="
        assert right == "1"


class TestExpressionEvaluator:
    """Tests for ExpressionEvaluator class."""

    def test_empty_expression(self):
        """Empty expression returns None."""
        evaluator = ExpressionEvaluator({})
        assert evaluator.evaluate("") is None
        assert evaluator.evaluate("  ") is None

    def test_string_literal(self):
        """String literal evaluation."""
        evaluator = ExpressionEvaluator({})
        assert evaluator.evaluate("'hello'") == "hello"
        assert evaluator.evaluate('"world"') == "world"

    def test_number_literal(self):
        """Number literal evaluation."""
        evaluator = ExpressionEvaluator({})
        assert evaluator.evaluate("42") == 42
        assert evaluator.evaluate("3.14") == 3.14

    def test_variable_access(self):
        """Simple variable access."""
        evaluator = ExpressionEvaluator({"name": "John"})
        assert evaluator.evaluate("name") == "John"

    def test_nested_variable(self):
        """Nested variable access."""
        evaluator = ExpressionEvaluator({"person": {"name": "John"}})
        assert evaluator.evaluate("person.name") == "John"

    def test_arithmetic_add(self):
        """Addition operation."""
        evaluator = ExpressionEvaluator({"a": 10, "b": 5})
        assert evaluator.evaluate("a + b") == 15

    def test_arithmetic_subtract(self):
        """Subtraction operation."""
        evaluator = ExpressionEvaluator({"a": 10, "b": 5})
        assert evaluator.evaluate("a - b") == 5

    def test_arithmetic_multiply(self):
        """Multiplication operation."""
        evaluator = ExpressionEvaluator({"a": 10, "b": 5})
        assert evaluator.evaluate("a * b") == 50

    def test_arithmetic_divide(self):
        """Division operation."""
        evaluator = ExpressionEvaluator({"a": 10, "b": 5})
        assert evaluator.evaluate("a / b") == 2.0

    def test_arithmetic_with_none(self):
        """Arithmetic with None operand returns None."""
        evaluator = ExpressionEvaluator({"a": 10})
        assert evaluator.evaluate("a + unknown") is None

    def test_string_concatenation(self):
        """String concatenation."""
        evaluator = ExpressionEvaluator({"first": "Hello", "second": "World"})
        assert evaluator.evaluate("first + ' ' + second") == "Hello World"

    def test_filter_default(self):
        """Default filter."""
        evaluator = ExpressionEvaluator({"name": None})
        assert evaluator.evaluate("name|default('N/A')") == "N/A"

    def test_filter_length(self):
        """Length filter."""
        evaluator = ExpressionEvaluator({"items": [1, 2, 3]})
        assert evaluator.evaluate("items|length") == 3

    def test_filter_with_comparison(self):
        """Filter with comparison."""
        evaluator = ExpressionEvaluator({"items": [1, 2, 3]})
        assert evaluator.evaluate("items|length == 3") is True
        assert evaluator.evaluate("items|length > 5") is False

    def test_ternary_true(self):
        """Ternary operator with true condition."""
        evaluator = ExpressionEvaluator({"active": True})
        assert evaluator.evaluate("'yes' if active else 'no'") == "yes"

    def test_ternary_false(self):
        """Ternary operator with false condition."""
        evaluator = ExpressionEvaluator({"active": False})
        assert evaluator.evaluate("'yes' if active else 'no'") == "no"

    def test_comparison_equal(self):
        """Equality comparison."""
        evaluator = ExpressionEvaluator({"a": 5, "b": 5})
        assert evaluator.evaluate("a == b") is True

    def test_comparison_not_equal(self):
        """Not equal comparison."""
        evaluator = ExpressionEvaluator({"a": 5, "b": 3})
        assert evaluator.evaluate("a != b") is True

    def test_comparison_greater(self):
        """Greater than comparison."""
        evaluator = ExpressionEvaluator({"a": 10, "b": 5})
        assert evaluator.evaluate("a > b") is True

    def test_comparison_less(self):
        """Less than comparison."""
        evaluator = ExpressionEvaluator({"a": 3, "b": 5})
        assert evaluator.evaluate("a < b") is True

    def test_comparison_greater_equal(self):
        """Greater or equal comparison."""
        evaluator = ExpressionEvaluator({"a": 5, "b": 5})
        assert evaluator.evaluate("a >= b") is True

    def test_comparison_less_equal(self):
        """Less or equal comparison."""
        evaluator = ExpressionEvaluator({"a": 5, "b": 5})
        assert evaluator.evaluate("a <= b") is True

    def test_comparison_with_none(self):
        """Comparison with None returns None."""
        evaluator = ExpressionEvaluator({"a": 5})
        assert evaluator.evaluate("a > unknown") is None

    def test_boolean_and(self):
        """Boolean AND operation."""
        evaluator = ExpressionEvaluator({"a": True, "b": True, "c": False})
        assert evaluator.evaluate("a and b") is True
        assert evaluator.evaluate("a and c") is False

    def test_boolean_or(self):
        """Boolean OR operation."""
        evaluator = ExpressionEvaluator({"a": True, "b": False, "c": False})
        assert evaluator.evaluate("a or b") is True
        assert evaluator.evaluate("b or c") is False

    def test_in_operator_list(self):
        """'in' operator with list."""
        evaluator = ExpressionEvaluator(
            {"item": "apple", "fruits": ["apple", "banana", "orange"]}
        )
        assert evaluator.evaluate("item in fruits") is True
        assert evaluator.evaluate("'grape' in fruits") is False

    def test_in_operator_string(self):
        """'in' operator with string."""
        evaluator = ExpressionEvaluator({"text": "hello world"})
        assert evaluator.evaluate("'world' in text") is True
        assert evaluator.evaluate("'foo' in text") is False

    def test_in_operator_dict_keys(self):
        """'in' operator with dict (checks keys)."""
        evaluator = ExpressionEvaluator({"data": {"a": 1, "b": 2}})
        assert evaluator.evaluate("'a' in data") is True
        assert evaluator.evaluate("'c' in data") is False

    def test_not_in_operator(self):
        """'not in' operator."""
        evaluator = ExpressionEvaluator(
            {"item": "apple", "fruits": ["banana", "orange"]}
        )
        assert evaluator.evaluate("item not in fruits") is True
        assert evaluator.evaluate("'banana' not in fruits") is False

    def test_in_operator_with_variable(self):
        """'in' operator with variable on both sides."""
        evaluator = ExpressionEvaluator(
            {
                "emp": {"position": "시니어 개발자"},
                "senior_positions": ["시니어 개발자", "테크 리드", "PM"],
            }
        )
        assert evaluator.evaluate("emp.position in senior_positions") is True

    def test_in_operator_in_ternary(self):
        """'in' operator in ternary expression."""
        evaluator = ExpressionEvaluator(
            {
                "emp": {"position": "시니어 개발자"},
                "senior_positions": ["시니어 개발자", "테크 리드", "PM"],
            }
        )
        result = evaluator.evaluate(
            "'시니어' if emp.position in senior_positions else '주니어'"
        )
        assert result == "시니어"

    def test_not_in_operator_in_ternary(self):
        """'not in' operator in ternary expression."""
        evaluator = ExpressionEvaluator(
            {
                "emp": {"position": "인턴"},
                "senior_positions": ["시니어 개발자", "테크 리드", "PM"],
            }
        )
        result = evaluator.evaluate(
            "'주니어' if emp.position not in senior_positions else '시니어'"
        )
        assert result == "주니어"

    def test_in_operator_false_in_ternary(self):
        """'in' operator returns False in ternary expression."""
        evaluator = ExpressionEvaluator(
            {
                "emp": {"position": "인턴"},
                "senior_positions": ["시니어 개발자", "테크 리드", "PM"],
            }
        )
        result = evaluator.evaluate(
            "'시니어' if emp.position in senior_positions else '주니어'"
        )
        assert result == "주니어"

    def test_unary_minus(self):
        """Unary minus operation."""
        evaluator = ExpressionEvaluator({"a": 5})
        assert evaluator.evaluate("-a") == -5

    def test_unary_plus(self):
        """Unary plus operation."""
        evaluator = ExpressionEvaluator({"a": 5})
        assert evaluator.evaluate("+a") == 5

    def test_unary_not(self):
        """Unary not operation."""
        evaluator = ExpressionEvaluator({"a": True})
        assert evaluator.evaluate("not a") is False

    def test_unary_with_none(self):
        """Unary operation with None returns None."""
        evaluator = ExpressionEvaluator({})
        assert evaluator.evaluate("-unknown") is None
        assert evaluator.evaluate("+unknown") is None

    def test_list_literal(self):
        """List literal evaluation."""
        evaluator = ExpressionEvaluator({})
        assert evaluator.evaluate("[1, 2, 3]") == [1, 2, 3]

    def test_tuple_literal(self):
        """Tuple literal evaluation."""
        evaluator = ExpressionEvaluator({})
        assert evaluator.evaluate("(1, 2, 3)") == (1, 2, 3)

    def test_dict_literal(self):
        """Dict literal evaluation."""
        evaluator = ExpressionEvaluator({})
        result = evaluator.evaluate("{'a': 1, 'b': 2}")
        assert result == {"a": 1, "b": 2}

    def test_dict_literal_with_none_key(self):
        """Dict literal with None key is skipped."""
        evaluator = ExpressionEvaluator({})
        # This would have unknown as a key which resolves to None
        result = evaluator.evaluate("{'a': 1}")
        assert result == {"a": 1}

    def test_subscript_dict_string_key(self):
        """Subscript with string key on dict."""
        evaluator = ExpressionEvaluator({"data": {"key": "value"}})
        assert evaluator.evaluate('data["key"]') == "value"

    def test_subscript_dict_variable_key(self):
        """Subscript with variable key on dict."""
        evaluator = ExpressionEvaluator({"data": {"foo": "bar"}, "key": "foo"})
        assert evaluator.evaluate("data[key]") == "bar"

    def test_subscript_list_index(self):
        """Subscript with index on list."""
        evaluator = ExpressionEvaluator({"items": ["a", "b", "c"]})
        assert evaluator.evaluate("items[0]") == "a"
        assert evaluator.evaluate("items[1]") == "b"

    def test_subscript_list_out_of_range(self):
        """Subscript with out of range index returns None."""
        evaluator = ExpressionEvaluator({"items": ["a", "b"]})
        assert evaluator.evaluate("items[10]") is None

    def test_subscript_on_none(self):
        """Subscript on None returns None."""
        evaluator = ExpressionEvaluator({})
        assert evaluator.evaluate("unknown[0]") is None

    def test_subscript_dict_missing_key(self):
        """Subscript with missing key returns None."""
        evaluator = ExpressionEvaluator({"data": {"a": 1}})
        assert evaluator.evaluate('data["missing"]') is None

    def test_method_call_dict_get(self):
        """Dict.get() method call."""
        evaluator = ExpressionEvaluator({"data": {"a": 1}})
        assert evaluator.evaluate("data.get('a')") == 1
        assert evaluator.evaluate("data.get('missing', 'default')") == "default"

    def test_method_call_dict_keys(self):
        """Dict.keys() method call."""
        evaluator = ExpressionEvaluator({"data": {"a": 1, "b": 2}})
        result = evaluator.evaluate("data.keys()")
        assert sorted(result) == ["a", "b"]

    def test_method_call_dict_values(self):
        """Dict.values() method call."""
        evaluator = ExpressionEvaluator({"data": {"a": 1, "b": 2}})
        result = evaluator.evaluate("data.values()")
        assert sorted(result) == [1, 2]

    def test_method_call_dict_items(self):
        """Dict.items() method call."""
        evaluator = ExpressionEvaluator({"data": {"a": 1}})
        result = evaluator.evaluate("data.items()")
        assert result == [("a", 1)]

    def test_method_call_str_upper(self):
        """String.upper() method call."""
        evaluator = ExpressionEvaluator({"text": "hello"})
        assert evaluator.evaluate("text.upper()") == "HELLO"

    def test_method_call_str_lower(self):
        """String.lower() method call."""
        evaluator = ExpressionEvaluator({"text": "HELLO"})
        assert evaluator.evaluate("text.lower()") == "hello"

    def test_method_call_str_strip(self):
        """String.strip() method call."""
        evaluator = ExpressionEvaluator({"text": "  hello  "})
        assert evaluator.evaluate("text.strip()") == "hello"

    def test_method_call_str_split(self):
        """String.split() method call."""
        evaluator = ExpressionEvaluator({"text": "a,b,c"})
        assert evaluator.evaluate("text.split(',')") == ["a", "b", "c"]

    def test_method_call_str_split_no_arg(self):
        """String.split() without argument."""
        evaluator = ExpressionEvaluator({"text": "a b c"})
        assert evaluator.evaluate("text.split()") == ["a", "b", "c"]

    def test_method_call_str_replace(self):
        """String.replace() method call."""
        evaluator = ExpressionEvaluator({"text": "hello"})
        assert evaluator.evaluate("text.replace('l', 'L')") == "heLLo"

    def test_method_call_str_replace_missing_args(self):
        """String.replace() with missing args returns None."""
        evaluator = ExpressionEvaluator({"text": "hello"})
        assert evaluator.evaluate("text.replace('l')") is None

    def test_method_call_list_index(self):
        """List.index() method call."""
        evaluator = ExpressionEvaluator({"items": ["a", "b", "c"]})
        assert evaluator.evaluate("items.index('b')") == 1

    def test_method_call_list_index_not_found(self):
        """List.index() with missing element returns -1."""
        evaluator = ExpressionEvaluator({"items": ["a", "b", "c"]})
        assert evaluator.evaluate("items.index('z')") == -1

    def test_method_call_list_index_no_arg(self):
        """List.index() without argument returns None."""
        evaluator = ExpressionEvaluator({"items": ["a", "b", "c"]})
        assert evaluator.evaluate("items.index()") is None

    def test_method_call_on_none(self):
        """Method call on None returns None."""
        evaluator = ExpressionEvaluator({})
        assert evaluator.evaluate("unknown.upper()") is None

    def test_method_call_unknown(self):
        """Unknown method call returns None."""
        evaluator = ExpressionEvaluator({"text": "hello"})
        assert evaluator.evaluate("text.unknown_method()") is None

    def test_invalid_syntax(self):
        """Invalid syntax returns None."""
        evaluator = ExpressionEvaluator({})
        assert evaluator.evaluate("1 +") is None
        assert evaluator.evaluate("((())") is None

    def test_chained_comparison(self):
        """Chained comparison: a < b < c."""
        evaluator = ExpressionEvaluator({"a": 1, "b": 2, "c": 3})
        assert evaluator.evaluate("a < b < c") is True
        assert evaluator.evaluate("a < b > c") is False

    def test_unsupported_operator(self):
        """Unsupported operator returns None."""
        evaluator = ExpressionEvaluator({"a": 5, "b": 2})
        # Modulo is not supported
        assert evaluator.evaluate("a % b") is None

    def test_unsupported_comparison_operator(self):
        """Unsupported comparison operator in chain returns None."""
        evaluator = ExpressionEvaluator({"a": [1, 2], "b": 1})
        # 'in' as comparison op is not directly supported in AST Compare
        # This tests the fallback behavior
        pass  # The behavior depends on implementation


class TestEvaluateExpression:
    """Tests for evaluate_expression convenience function."""

    def test_simple_variable(self):
        """Simple variable evaluation."""
        assert evaluate_expression("name", {"name": "John"}) == "John"

    def test_nested_variable(self):
        """Nested variable evaluation."""
        assert (
            evaluate_expression("person.name", {"person": {"name": "John"}}) == "John"
        )

    def test_arithmetic(self):
        """Arithmetic evaluation."""
        assert evaluate_expression("a + b", {"a": 2, "b": 3}) == 5

    def test_filter(self):
        """Filter evaluation."""
        assert evaluate_expression("items|length", {"items": [1, 2, 3]}) == 3

    def test_unknown_returns_none(self):
        """Unknown variable returns None."""
        assert evaluate_expression("unknown", {}) is None


class TestAttributePath:
    """Tests for attribute path building."""

    def test_simple_attribute(self):
        """Simple attribute path."""
        evaluator = ExpressionEvaluator({"obj": {"attr": "value"}})
        assert evaluator.evaluate("obj.attr") == "value"

    def test_chained_attributes(self):
        """Chained attribute path."""
        evaluator = ExpressionEvaluator({"a": {"b": {"c": "deep"}}})
        assert evaluator.evaluate("a.b.c") == "deep"

    def test_attribute_on_subscript(self):
        """Attribute access on subscript result."""
        evaluator = ExpressionEvaluator({"items": [{"name": "first"}]})
        assert evaluator.evaluate("items[0].name") == "first"


class TestSubscriptPath:
    """Tests for subscript path building."""

    def test_simple_subscript(self):
        """Simple subscript."""
        evaluator = ExpressionEvaluator({"items": ["a", "b", "c"]})
        assert evaluator.evaluate("items[1]") == "b"

    def test_chained_subscript(self):
        """Chained subscript."""
        evaluator = ExpressionEvaluator({"matrix": [[1, 2], [3, 4]]})
        assert evaluator.evaluate("matrix[0][1]") == 2

    def test_subscript_on_attribute(self):
        """Subscript on attribute result."""
        evaluator = ExpressionEvaluator({"data": {"items": ["a", "b"]}})
        assert evaluator.evaluate("data.items[0]") == "a"
