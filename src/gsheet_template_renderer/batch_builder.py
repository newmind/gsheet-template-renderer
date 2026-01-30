"""
Batch request builder for Google Sheets API.
Constructs batchUpdate request bodies efficiently.
"""

from typing import Any


class BatchBuilder:
    """Builder for constructing Google Sheets batchUpdate requests."""

    def __init__(self):
        """Initialize with empty requests list."""
        self._requests: list[dict] = []

    def _grid_range(
        self, sheet_id: int, start_row: int, end_row: int, start_col: int, end_col: int
    ) -> dict:
        """Create a GridRange object (all indices are 0-based)."""
        return {
            "sheetId": sheet_id,
            "startRowIndex": start_row,
            "endRowIndex": end_row,
            "startColumnIndex": start_col,
            "endColumnIndex": end_col,
        }

    def add_update_cells(
        self,
        sheet_id: int,
        start_row: int,
        start_col: int,
        rows_data: list[list[dict]],
        fields: str = "userEnteredValue,userEnteredFormat,textFormatRuns",
    ) -> "BatchBuilder":
        """
        Add an updateCells request.

        Args:
            sheet_id: Sheet ID
            start_row: Starting row index (0-based)
            start_col: Starting column index (0-based)
            rows_data: 2D list of cell data dicts with keys like
                       userEnteredValue, userEnteredFormat, textFormatRuns
            fields: Fields to update (default includes value, format, and rich text)

        Returns:
            Self for chaining
        """
        if not rows_data:
            return self

        end_row = start_row + len(rows_data)
        max_cols = max(len(row) for row in rows_data) if rows_data else 0
        end_col = start_col + max_cols

        rows = []
        for row_data in rows_data:
            values = []
            for cell_data in row_data:
                values.append(cell_data if cell_data else {})
            rows.append({"values": values})

        self._requests.append(
            {
                "updateCells": {
                    "range": self._grid_range(
                        sheet_id, start_row, end_row, start_col, end_col
                    ),
                    "rows": rows,
                    "fields": fields,
                }
            }
        )
        return self

    def add_format(
        self,
        sheet_id: int,
        start_row: int,
        end_row: int,
        start_col: int,
        end_col: int,
        cell_format: dict,
    ) -> "BatchBuilder":
        """
        Add a repeatCell request for formatting.

        Args:
            sheet_id: Sheet ID
            start_row: Starting row index (0-based)
            end_row: Ending row index (exclusive, 0-based)
            start_col: Starting column index (0-based)
            end_col: Ending column index (exclusive, 0-based)
            cell_format: CellFormat dict to apply

        Returns:
            Self for chaining
        """
        self._requests.append(
            {
                "repeatCell": {
                    "range": self._grid_range(
                        sheet_id, start_row, end_row, start_col, end_col
                    ),
                    "cell": {"userEnteredFormat": cell_format},
                    "fields": "userEnteredFormat",
                }
            }
        )
        return self

    def add_rich_text(
        self, sheet_id: int, row: int, col: int, text: str, runs: list[dict]
    ) -> "BatchBuilder":
        """
        Add an updateCells request for a cell with Rich Text.

        Args:
            sheet_id: Sheet ID
            row: Row index (0-based)
            col: Column index (0-based)
            text: The text content
            runs: textFormatRuns list with startIndex and format

        Returns:
            Self for chaining
        """
        self._requests.append(
            {
                "updateCells": {
                    "range": self._grid_range(sheet_id, row, row + 1, col, col + 1),
                    "rows": [
                        {
                            "values": [
                                {
                                    "userEnteredValue": {"stringValue": text},
                                    "textFormatRuns": runs,
                                }
                            ]
                        }
                    ],
                    "fields": "userEnteredValue,textFormatRuns",
                }
            }
        )
        return self

    def add_value(
        self,
        sheet_id: int,
        row: int,
        col: int,
        value: Any,
        cell_format: dict | None = None,
    ) -> "BatchBuilder":
        """
        Add an updateCells request for a single cell value.

        Args:
            sheet_id: Sheet ID
            row: Row index (0-based)
            col: Column index (0-based)
            value: Cell value (str, int, float, bool)
            cell_format: Optional CellFormat dict

        Returns:
            Self for chaining
        """
        cell_data: dict = {}

        # Determine value type
        if value is None:
            cell_data["userEnteredValue"] = {}
        elif isinstance(value, bool):
            cell_data["userEnteredValue"] = {"boolValue": value}
        elif isinstance(value, (int, float)):
            cell_data["userEnteredValue"] = {"numberValue": value}
        elif isinstance(value, str) and value.startswith("="):
            cell_data["userEnteredValue"] = {"formulaValue": value}
        else:
            cell_data["userEnteredValue"] = {"stringValue": str(value)}

        if cell_format:
            cell_data["userEnteredFormat"] = cell_format

        fields = "userEnteredValue"
        if cell_format:
            fields += ",userEnteredFormat"

        self._requests.append(
            {
                "updateCells": {
                    "range": self._grid_range(sheet_id, row, row + 1, col, col + 1),
                    "rows": [{"values": [cell_data]}],
                    "fields": fields,
                }
            }
        )
        return self

    def add_merge(
        self, sheet_id: int, start_row: int, end_row: int, start_col: int, end_col: int
    ) -> "BatchBuilder":
        """
        Add a mergeCells request.

        Args:
            sheet_id: Sheet ID
            start_row: Starting row index (0-based)
            end_row: Ending row index (exclusive, 0-based)
            start_col: Starting column index (0-based)
            end_col: Ending column index (exclusive, 0-based)

        Returns:
            Self for chaining
        """
        self._requests.append(
            {
                "mergeCells": {
                    "range": self._grid_range(
                        sheet_id, start_row, end_row, start_col, end_col
                    ),
                    "mergeType": "MERGE_ALL",
                }
            }
        )
        return self

    def add_unmerge(
        self, sheet_id: int, start_row: int, end_row: int, start_col: int, end_col: int
    ) -> "BatchBuilder":
        """
        Add an unmergeCells request.

        Args:
            sheet_id: Sheet ID
            start_row: Starting row index (0-based)
            end_row: Ending row index (exclusive, 0-based)
            start_col: Starting column index (0-based)
            end_col: Ending column index (exclusive, 0-based)

        Returns:
            Self for chaining
        """
        self._requests.append(
            {
                "unmergeCells": {
                    "range": self._grid_range(
                        sheet_id, start_row, end_row, start_col, end_col
                    )
                }
            }
        )
        return self

    def add_delete_rows(
        self, sheet_id: int, start_row: int, end_row: int
    ) -> "BatchBuilder":
        """
        Add a deleteDimension request for rows.

        Args:
            sheet_id: Sheet ID
            start_row: Starting row index (0-based)
            end_row: Ending row index (exclusive, 0-based)

        Returns:
            Self for chaining
        """
        self._requests.append(
            {
                "deleteDimension": {
                    "range": {
                        "sheetId": sheet_id,
                        "dimension": "ROWS",
                        "startIndex": start_row,
                        "endIndex": end_row,
                    }
                }
            }
        )
        return self

    def add_insert_rows(
        self, sheet_id: int, start_row: int, num_rows: int
    ) -> "BatchBuilder":
        """
        Add an insertDimension request for rows.

        Args:
            sheet_id: Sheet ID
            start_row: Starting row index where rows will be inserted (0-based)
            num_rows: Number of rows to insert

        Returns:
            Self for chaining
        """
        self._requests.append(
            {
                "insertDimension": {
                    "range": {
                        "sheetId": sheet_id,
                        "dimension": "ROWS",
                        "startIndex": start_row,
                        "endIndex": start_row + num_rows,
                    },
                    "inheritFromBefore": start_row > 0,
                }
            }
        )
        return self

    def build(self) -> dict:
        """
        Build the complete batchUpdate request body.

        Returns:
            Dict with "requests" key containing all accumulated requests
        """
        return {"requests": self._requests.copy()}

    def clear(self) -> "BatchBuilder":
        """
        Clear all accumulated requests.

        Returns:
            Self for chaining
        """
        self._requests.clear()
        return self

    def __len__(self) -> int:
        """Return number of accumulated requests."""
        return len(self._requests)

    def __bool__(self) -> bool:
        """Return True if there are pending requests."""
        return len(self._requests) > 0
