"""Tests for the batch_builder module."""

import pytest
from gsheet_template_renderer.batch_builder import BatchBuilder


class TestBatchBuilderInit:
    def test_init_empty(self):
        builder = BatchBuilder()
        assert len(builder) == 0
        assert not builder

    def test_bool_empty(self):
        builder = BatchBuilder()
        assert not bool(builder)

    def test_bool_with_requests(self):
        builder = BatchBuilder()
        builder.add_merge(0, 0, 2, 0, 2)
        assert bool(builder)


class TestGridRange:
    def test_grid_range(self):
        builder = BatchBuilder()
        result = builder._grid_range(1, 0, 10, 0, 5)
        assert result == {
            "sheetId": 1,
            "startRowIndex": 0,
            "endRowIndex": 10,
            "startColumnIndex": 0,
            "endColumnIndex": 5,
        }


class TestAddUpdateCells:
    def test_add_update_cells_basic(self):
        builder = BatchBuilder()
        rows_data = [
            [{"userEnteredValue": {"stringValue": "A"}}],
            [{"userEnteredValue": {"stringValue": "B"}}],
        ]
        result = builder.add_update_cells(0, 0, 0, rows_data)
        assert result is builder
        assert len(builder) == 1
        req = builder.build()["requests"][0]
        assert "updateCells" in req
        assert req["updateCells"]["range"]["startRowIndex"] == 0
        assert req["updateCells"]["range"]["endRowIndex"] == 2

    def test_add_update_cells_empty(self):
        builder = BatchBuilder()
        result = builder.add_update_cells(0, 0, 0, [])
        assert result is builder
        assert len(builder) == 0

    def test_add_update_cells_with_none_cells(self):
        builder = BatchBuilder()
        rows_data = [[None, {"userEnteredValue": {"stringValue": "B"}}]]
        builder.add_update_cells(0, 0, 0, rows_data)
        req = builder.build()["requests"][0]
        assert req["updateCells"]["rows"][0]["values"][0] == {}

    def test_add_update_cells_custom_fields(self):
        builder = BatchBuilder()
        rows_data = [[{"userEnteredValue": {"stringValue": "A"}}]]
        builder.add_update_cells(0, 0, 0, rows_data, fields="userEnteredValue")
        req = builder.build()["requests"][0]
        assert req["updateCells"]["fields"] == "userEnteredValue"


class TestAddFormat:
    def test_add_format(self):
        builder = BatchBuilder()
        cell_format = {"textFormat": {"bold": True}}
        result = builder.add_format(0, 0, 5, 0, 3, cell_format)
        assert result is builder
        assert len(builder) == 1
        req = builder.build()["requests"][0]
        assert "repeatCell" in req
        assert req["repeatCell"]["cell"]["userEnteredFormat"] == cell_format
        assert req["repeatCell"]["fields"] == "userEnteredFormat"


class TestAddRichText:
    def test_add_rich_text(self):
        builder = BatchBuilder()
        runs = [{"startIndex": 0, "format": {"bold": True}}]
        result = builder.add_rich_text(0, 5, 2, "Hello World", runs)
        assert result is builder
        assert len(builder) == 1
        req = builder.build()["requests"][0]
        assert "updateCells" in req
        cell = req["updateCells"]["rows"][0]["values"][0]
        assert cell["userEnteredValue"]["stringValue"] == "Hello World"
        assert cell["textFormatRuns"] == runs


class TestAddValue:
    def test_add_value_string(self):
        builder = BatchBuilder()
        result = builder.add_value(0, 0, 0, "Hello")
        assert result is builder
        req = builder.build()["requests"][0]
        cell = req["updateCells"]["rows"][0]["values"][0]
        assert cell["userEnteredValue"]["stringValue"] == "Hello"

    def test_add_value_int(self):
        builder = BatchBuilder()
        builder.add_value(0, 0, 0, 42)
        req = builder.build()["requests"][0]
        cell = req["updateCells"]["rows"][0]["values"][0]
        assert cell["userEnteredValue"]["numberValue"] == 42

    def test_add_value_float(self):
        builder = BatchBuilder()
        builder.add_value(0, 0, 0, 3.14)
        req = builder.build()["requests"][0]
        cell = req["updateCells"]["rows"][0]["values"][0]
        assert cell["userEnteredValue"]["numberValue"] == 3.14

    def test_add_value_bool(self):
        builder = BatchBuilder()
        builder.add_value(0, 0, 0, True)
        req = builder.build()["requests"][0]
        cell = req["updateCells"]["rows"][0]["values"][0]
        assert cell["userEnteredValue"]["boolValue"] is True

    def test_add_value_formula(self):
        builder = BatchBuilder()
        builder.add_value(0, 0, 0, "=SUM(A1:A10)")
        req = builder.build()["requests"][0]
        cell = req["updateCells"]["rows"][0]["values"][0]
        assert cell["userEnteredValue"]["formulaValue"] == "=SUM(A1:A10)"

    def test_add_value_none(self):
        builder = BatchBuilder()
        builder.add_value(0, 0, 0, None)
        req = builder.build()["requests"][0]
        cell = req["updateCells"]["rows"][0]["values"][0]
        assert cell["userEnteredValue"] == {}

    def test_add_value_with_format(self):
        builder = BatchBuilder()
        cell_format = {"textFormat": {"bold": True}}
        builder.add_value(0, 0, 0, "Test", cell_format)
        req = builder.build()["requests"][0]
        cell = req["updateCells"]["rows"][0]["values"][0]
        assert cell["userEnteredFormat"] == cell_format
        assert "userEnteredFormat" in req["updateCells"]["fields"]


class TestAddMerge:
    def test_add_merge(self):
        builder = BatchBuilder()
        result = builder.add_merge(0, 0, 3, 0, 2)
        assert result is builder
        assert len(builder) == 1
        req = builder.build()["requests"][0]
        assert "mergeCells" in req
        assert req["mergeCells"]["mergeType"] == "MERGE_ALL"
        assert req["mergeCells"]["range"]["startRowIndex"] == 0
        assert req["mergeCells"]["range"]["endRowIndex"] == 3


class TestAddUnmerge:
    def test_add_unmerge(self):
        builder = BatchBuilder()
        result = builder.add_unmerge(0, 0, 3, 0, 2)
        assert result is builder
        assert len(builder) == 1
        req = builder.build()["requests"][0]
        assert "unmergeCells" in req
        assert req["unmergeCells"]["range"]["startRowIndex"] == 0


class TestAddDeleteRows:
    def test_add_delete_rows(self):
        builder = BatchBuilder()
        result = builder.add_delete_rows(0, 5, 10)
        assert result is builder
        assert len(builder) == 1
        req = builder.build()["requests"][0]
        assert "deleteDimension" in req
        assert req["deleteDimension"]["range"]["dimension"] == "ROWS"
        assert req["deleteDimension"]["range"]["startIndex"] == 5
        assert req["deleteDimension"]["range"]["endIndex"] == 10


class TestAddInsertRows:
    def test_add_insert_rows_at_start(self):
        builder = BatchBuilder()
        result = builder.add_insert_rows(0, 0, 5)
        assert result is builder
        req = builder.build()["requests"][0]
        assert "insertDimension" in req
        assert req["insertDimension"]["range"]["startIndex"] == 0
        assert req["insertDimension"]["range"]["endIndex"] == 5
        assert req["insertDimension"]["inheritFromBefore"] is False

    def test_add_insert_rows_middle(self):
        builder = BatchBuilder()
        builder.add_insert_rows(0, 10, 3)
        req = builder.build()["requests"][0]
        assert req["insertDimension"]["inheritFromBefore"] is True


class TestBuild:
    def test_build(self):
        builder = BatchBuilder()
        builder.add_merge(0, 0, 2, 0, 2)
        builder.add_value(0, 0, 0, "Test")
        result = builder.build()
        assert "requests" in result
        assert len(result["requests"]) == 2

    def test_build_returns_copy(self):
        builder = BatchBuilder()
        builder.add_merge(0, 0, 2, 0, 2)
        result1 = builder.build()
        result2 = builder.build()
        assert result1["requests"] is not result2["requests"]


class TestClear:
    def test_clear(self):
        builder = BatchBuilder()
        builder.add_merge(0, 0, 2, 0, 2)
        builder.add_value(0, 0, 0, "Test")
        assert len(builder) == 2
        result = builder.clear()
        assert result is builder
        assert len(builder) == 0


class TestChaining:
    def test_method_chaining(self):
        builder = BatchBuilder()
        result = (
            builder.add_merge(0, 0, 2, 0, 2)
            .add_value(0, 0, 0, "Test")
            .add_format(0, 0, 1, 0, 1, {"bold": True})
            .add_delete_rows(0, 10, 15)
            .add_insert_rows(0, 5, 3)
        )
        assert result is builder
        assert len(builder) == 5
