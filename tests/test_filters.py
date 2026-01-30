"""Tests for filters.py - Filter functions."""

import pytest

from gsheet_template_renderer.filters import (
    filter_default,
    filter_length,
    filter_join,
    filter_upper,
    filter_lower,
    filter_title,
    filter_trim,
    filter_replace,
    filter_round,
    filter_abs,
    filter_int,
    filter_float,
    filter_first,
    filter_last,
    get_filter,
    apply_filter,
    parse_filter_expression,
    _split_filters,
    _parse_single_filter,
    _parse_filter_args,
    _parse_arg_value,
    _unescape_string,
    register_filter,
    FILTERS,
)


class TestFilterDefault:
    """Tests for default filter."""

    def test_none_value(self):
        """None value returns default."""
        assert filter_default(None, "N/A") == "N/A"

    def test_non_none_value(self):
        """Non-None value is returned."""
        assert filter_default("hello", "N/A") == "hello"

    def test_default_empty_string(self):
        """Default with empty string."""
        assert filter_default(None) == ""

    def test_zero_value(self):
        """Zero is not None, so it's returned."""
        assert filter_default(0, "N/A") == 0

    def test_empty_string_value(self):
        """Empty string is not None, so it's returned."""
        assert filter_default("", "N/A") == ""


class TestFilterLength:
    """Tests for length filter."""

    def test_list_length(self):
        """List length."""
        assert filter_length([1, 2, 3]) == 3

    def test_string_length(self):
        """String length."""
        assert filter_length("hello") == 5

    def test_dict_length(self):
        """Dict length (number of keys)."""
        assert filter_length({"a": 1, "b": 2}) == 2

    def test_none_value(self):
        """None returns 0."""
        assert filter_length(None) == 0

    def test_non_iterable(self):
        """Non-iterable returns 0."""
        assert filter_length(123) == 0

    def test_empty_list(self):
        """Empty list returns 0."""
        assert filter_length([]) == 0


class TestFilterJoin:
    """Tests for join filter."""

    def test_list_with_separator(self):
        """List with separator."""
        assert filter_join(["a", "b", "c"], ",") == "a,b,c"

    def test_list_without_separator(self):
        """List without separator (empty string)."""
        assert filter_join(["a", "b", "c"]) == "abc"

    def test_tuple(self):
        """Tuple can be joined."""
        assert filter_join(("a", "b", "c"), "-") == "a-b-c"

    def test_non_list(self):
        """Non-list returns string representation."""
        assert filter_join("hello") == "hello"
        assert filter_join(123) == "123"

    def test_none_value(self):
        """None returns empty string."""
        assert filter_join(None) == ""

    def test_list_with_numbers(self):
        """List with numbers converts to strings."""
        assert filter_join([1, 2, 3], "-") == "1-2-3"


class TestFilterUpper:
    """Tests for upper filter."""

    def test_string(self):
        """String to uppercase."""
        assert filter_upper("hello") == "HELLO"

    def test_none(self):
        """None returns empty string."""
        assert filter_upper(None) == ""

    def test_number(self):
        """Number is converted to string then uppercased."""
        assert filter_upper(123) == "123"


class TestFilterLower:
    """Tests for lower filter."""

    def test_string(self):
        """String to lowercase."""
        assert filter_lower("HELLO") == "hello"

    def test_none(self):
        """None returns empty string."""
        assert filter_lower(None) == ""


class TestFilterTitle:
    """Tests for title filter."""

    def test_string(self):
        """String to title case."""
        assert filter_title("hello world") == "Hello World"

    def test_none(self):
        """None returns empty string."""
        assert filter_title(None) == ""


class TestFilterTrim:
    """Tests for trim filter."""

    def test_whitespace(self):
        """Trim whitespace."""
        assert filter_trim("  hello  ") == "hello"

    def test_none(self):
        """None returns empty string."""
        assert filter_trim(None) == ""

    def test_no_whitespace(self):
        """No whitespace to trim."""
        assert filter_trim("hello") == "hello"


class TestFilterReplace:
    """Tests for replace filter."""

    def test_simple_replace(self):
        """Simple replacement."""
        assert filter_replace("hello", "l", "L") == "heLLo"

    def test_none(self):
        """None returns empty string."""
        assert filter_replace(None, "a", "b") == ""

    def test_no_match(self):
        """No match leaves string unchanged."""
        assert filter_replace("hello", "x", "y") == "hello"


class TestFilterRound:
    """Tests for round filter."""

    def test_round_default(self):
        """Round to integer (default precision 0)."""
        assert filter_round(3.7) == 4.0
        assert filter_round(3.2) == 3.0

    def test_round_precision(self):
        """Round with precision."""
        assert filter_round(3.14159, 2) == 3.14

    def test_none(self):
        """None returns 0.0."""
        assert filter_round(None) == 0.0

    def test_invalid_type(self):
        """Invalid type returns 0.0."""
        assert filter_round("not a number") == 0.0

    def test_string_number(self):
        """String number is converted."""
        assert filter_round("3.7") == 4.0


class TestFilterAbs:
    """Tests for abs filter."""

    def test_negative(self):
        """Absolute value of negative."""
        assert filter_abs(-5) == 5

    def test_positive(self):
        """Absolute value of positive."""
        assert filter_abs(5) == 5

    def test_float(self):
        """Absolute value of float."""
        assert filter_abs(-3.14) == 3.14

    def test_none(self):
        """None returns 0."""
        assert filter_abs(None) == 0

    def test_string_number(self):
        """String number is converted."""
        assert filter_abs("-5") == 5.0

    def test_invalid_string(self):
        """Invalid string returns 0."""
        assert filter_abs("not a number") == 0


class TestFilterInt:
    """Tests for int filter."""

    def test_float_to_int(self):
        """Float to int."""
        assert filter_int(3.7) == 3

    def test_string_to_int(self):
        """String to int."""
        assert filter_int("42") == 42

    def test_none(self):
        """None returns default."""
        assert filter_int(None) == 0
        assert filter_int(None, 10) == 10

    def test_invalid_string(self):
        """Invalid string returns default."""
        assert filter_int("not a number") == 0
        assert filter_int("not a number", 10) == 10


class TestFilterFloat:
    """Tests for float filter."""

    def test_int_to_float(self):
        """Int to float."""
        assert filter_float(3) == 3.0

    def test_string_to_float(self):
        """String to float."""
        assert filter_float("3.14") == 3.14

    def test_none(self):
        """None returns default."""
        assert filter_float(None) == 0.0
        assert filter_float(None, 1.5) == 1.5

    def test_invalid_string(self):
        """Invalid string returns default."""
        assert filter_float("not a number") == 0.0
        assert filter_float("not a number", 1.5) == 1.5


class TestFilterFirst:
    """Tests for first filter."""

    def test_list(self):
        """First element of list."""
        assert filter_first([1, 2, 3]) == 1

    def test_string(self):
        """First character of string."""
        assert filter_first("hello") == "h"

    def test_tuple(self):
        """First element of tuple."""
        assert filter_first((1, 2, 3)) == 1

    def test_empty(self):
        """Empty sequence returns None."""
        assert filter_first([]) is None

    def test_none(self):
        """None returns None."""
        assert filter_first(None) is None

    def test_non_indexable(self):
        """Non-indexable returns None."""
        assert filter_first(123) is None


class TestFilterLast:
    """Tests for last filter."""

    def test_list(self):
        """Last element of list."""
        assert filter_last([1, 2, 3]) == 3

    def test_string(self):
        """Last character of string."""
        assert filter_last("hello") == "o"

    def test_tuple(self):
        """Last element of tuple."""
        assert filter_last((1, 2, 3)) == 3

    def test_empty(self):
        """Empty sequence returns None."""
        assert filter_last([]) is None

    def test_none(self):
        """None returns None."""
        assert filter_last(None) is None

    def test_non_indexable(self):
        """Non-indexable returns None."""
        assert filter_last(123) is None


class TestGetFilter:
    """Tests for get_filter function."""

    def test_existing_filter(self):
        """Get existing filter."""
        assert get_filter("default") is filter_default
        assert get_filter("length") is filter_length

    def test_missing_filter(self):
        """Missing filter returns None."""
        assert get_filter("nonexistent") is None


class TestApplyFilter:
    """Tests for apply_filter function."""

    def test_filter_without_args(self):
        """Apply filter without arguments."""
        assert apply_filter([1, 2, 3], "length") == 3

    def test_filter_with_args(self):
        """Apply filter with arguments."""
        assert apply_filter(None, "default", ["N/A"]) == "N/A"

    def test_unknown_filter(self):
        """Unknown filter returns original value."""
        assert apply_filter("hello", "nonexistent") == "hello"


class TestParseFilterExpression:
    """Tests for parse_filter_expression function."""

    def test_no_filters(self):
        """Expression without filters."""
        base, filters = parse_filter_expression("value")
        assert base == "value"
        assert filters == []

    def test_single_filter(self):
        """Single filter."""
        base, filters = parse_filter_expression("value|upper")
        assert base == "value"
        assert filters == [("upper", [])]

    def test_filter_with_args(self):
        """Filter with arguments."""
        base, filters = parse_filter_expression("value|default('N/A')")
        assert base == "value"
        assert filters == [("default", ["N/A"])]

    def test_multiple_filters(self):
        """Multiple filters chained."""
        base, filters = parse_filter_expression("value|trim|upper")
        assert base == "value"
        assert filters == [("trim", []), ("upper", [])]

    def test_pipe_in_string(self):
        """Pipe inside string is not a filter separator."""
        base, filters = parse_filter_expression('"a|b"')
        assert base == '"a|b"'
        assert filters == []


class TestSplitFilters:
    """Tests for _split_filters function."""

    def test_simple_split(self):
        """Simple split by pipe."""
        parts = _split_filters("a|b|c")
        assert parts == ["a", "b", "c"]

    def test_no_pipe(self):
        """No pipe returns single part."""
        parts = _split_filters("value")
        assert parts == ["value"]

    def test_pipe_in_string(self):
        """Pipe inside string is preserved."""
        parts = _split_filters('"a|b"|c')
        assert parts == ['"a|b"', "c"]

    def test_pipe_in_parentheses(self):
        """Pipe inside parentheses is preserved."""
        parts = _split_filters("func(a|b)|c")
        assert parts == ["func(a|b)", "c"]


class TestParseSingleFilter:
    """Tests for _parse_single_filter function."""

    def test_filter_no_args(self):
        """Filter without arguments."""
        name, args = _parse_single_filter("upper")
        assert name == "upper"
        assert args == []

    def test_filter_with_args(self):
        """Filter with arguments."""
        name, args = _parse_single_filter("default('N/A')")
        assert name == "default"
        assert args == ["N/A"]

    def test_filter_multiple_args(self):
        """Filter with multiple arguments."""
        name, args = _parse_single_filter("replace('a', 'b')")
        assert name == "replace"
        assert args == ["a", "b"]

    def test_invalid_filter(self):
        """Invalid filter name returns None."""
        name, args = _parse_single_filter("123invalid")
        assert name is None
        assert args == []


class TestParseFilterArgs:
    """Tests for _parse_filter_args function."""

    def test_empty_args(self):
        """Empty args string."""
        assert _parse_filter_args("") == []
        assert _parse_filter_args("  ") == []

    def test_single_string_arg(self):
        """Single string argument."""
        assert _parse_filter_args("'hello'") == ["hello"]
        assert _parse_filter_args('"hello"') == ["hello"]

    def test_multiple_args(self):
        """Multiple arguments."""
        assert _parse_filter_args("'a', 'b'") == ["a", "b"]

    def test_numeric_args(self):
        """Numeric arguments."""
        assert _parse_filter_args("10") == [10]
        assert _parse_filter_args("3.14") == [3.14]

    def test_mixed_args(self):
        """Mixed argument types."""
        assert _parse_filter_args("'hello', 10") == ["hello", 10]


class TestParseArgValue:
    """Tests for _parse_arg_value function."""

    def test_single_quoted_string(self):
        """Single-quoted string."""
        assert _parse_arg_value("'hello'") == "hello"

    def test_double_quoted_string(self):
        """Double-quoted string."""
        assert _parse_arg_value('"hello"') == "hello"

    def test_integer(self):
        """Integer value."""
        assert _parse_arg_value("42") == 42

    def test_float(self):
        """Float value."""
        assert _parse_arg_value("3.14") == 3.14

    def test_unquoted_string(self):
        """Unquoted string (non-numeric)."""
        assert _parse_arg_value("hello") == "hello"


class TestUnescapeString:
    """Tests for _unescape_string function."""

    def test_newline(self):
        """Escaped newline."""
        assert _unescape_string("line1\\nline2") == "line1\nline2"

    def test_tab(self):
        """Escaped tab."""
        assert _unescape_string("col1\\tcol2") == "col1\tcol2"

    def test_carriage_return(self):
        """Escaped carriage return."""
        assert _unescape_string("line1\\rline2") == "line1\rline2"

    def test_backslash(self):
        """Escaped backslash."""
        assert _unescape_string("path\\\\file") == "path\\file"

    def test_no_escapes(self):
        """String without escapes."""
        assert _unescape_string("hello") == "hello"


class TestRegisterFilter:
    """Tests for register_filter decorator."""

    def test_register_custom_filter(self):
        """Register a custom filter."""

        @register_filter("custom_test")
        def filter_custom_test(value):
            return f"custom:{value}"

        assert "custom_test" in FILTERS
        assert filter_custom_test("hello") == "custom:hello"
        assert apply_filter("hello", "custom_test") == "custom:hello"

        # Cleanup
        del FILTERS["custom_test"]
