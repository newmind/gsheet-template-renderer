"""Tests for sheet_client.py - Google Sheets API wrapper."""

from unittest import mock

import pytest
import gspread

from gsheet_template_renderer.sheet_client import (
    CellData,
    SheetData,
    SheetClient,
)
from gsheet_template_renderer.exceptions import (
    AuthenticationError,
    SheetAPIError,
)


class TestCellData:
    """Tests for CellData dataclass."""

    def test_default_values(self):
        """Default values for CellData."""
        cell = CellData()
        assert cell.value is None
        assert cell.formatted_value is None
        assert cell.format is None
        assert cell.text_format_runs is None

    def test_with_values(self):
        """CellData with specified values."""
        cell = CellData(
            value="hello",
            formatted_value="hello",
            format={"bold": True},
            text_format_runs=[{"startIndex": 0}],
        )
        assert cell.value == "hello"
        assert cell.formatted_value == "hello"
        assert cell.format == {"bold": True}
        assert cell.text_format_runs == [{"startIndex": 0}]

    def test_from_api_response_string(self):
        """Create CellData from API response with string value."""
        api_data = {
            "userEnteredValue": {"stringValue": "hello"},
            "formattedValue": "hello",
        }
        cell = CellData.from_api_response(api_data)
        assert cell.value == "hello"
        assert cell.formatted_value == "hello"

    def test_from_api_response_number(self):
        """Create CellData from API response with number value."""
        api_data = {
            "userEnteredValue": {"numberValue": 42},
            "formattedValue": "42",
        }
        cell = CellData.from_api_response(api_data)
        assert cell.value == 42
        assert cell.formatted_value == "42"

    def test_from_api_response_bool(self):
        """Create CellData from API response with boolean value."""
        api_data = {
            "userEnteredValue": {"boolValue": True},
            "formattedValue": "TRUE",
        }
        cell = CellData.from_api_response(api_data)
        assert cell.value is True
        assert cell.formatted_value == "TRUE"

    def test_from_api_response_formula(self):
        """Create CellData from API response with formula value."""
        api_data = {
            "userEnteredValue": {"formulaValue": "=SUM(A1:A10)"},
            "formattedValue": "100",
        }
        cell = CellData.from_api_response(api_data)
        assert cell.value == "=SUM(A1:A10)"
        assert cell.formatted_value == "100"

    def test_from_api_response_with_format(self):
        """Create CellData from API response with formatting."""
        api_data = {
            "userEnteredValue": {"stringValue": "hello"},
            "userEnteredFormat": {"textFormat": {"bold": True}},
        }
        cell = CellData.from_api_response(api_data)
        assert cell.format == {"textFormat": {"bold": True}}

    def test_from_api_response_with_text_runs(self):
        """Create CellData from API response with text format runs."""
        api_data = {
            "userEnteredValue": {"stringValue": "hello"},
            "textFormatRuns": [
                {"startIndex": 0, "format": {"bold": True}},
            ],
        }
        cell = CellData.from_api_response(api_data)
        assert cell.text_format_runs == [{"startIndex": 0, "format": {"bold": True}}]

    def test_from_api_response_empty(self):
        """Create CellData from empty API response."""
        api_data = {}
        cell = CellData.from_api_response(api_data)
        assert cell.value is None
        assert cell.formatted_value is None


class TestSheetData:
    """Tests for SheetData dataclass."""

    def test_default_values(self):
        """Default values for SheetData."""
        sheet = SheetData()
        assert sheet.rows == []
        assert sheet.merges == []
        assert sheet.sheet_id == 0
        assert sheet.title == ""
        assert sheet.max_row == 0
        assert sheet.max_col == 0

    def test_with_values(self):
        """SheetData with specified values."""
        rows = [[CellData(value="A1"), CellData(value="B1")]]
        merges = [{"startRowIndex": 0, "endRowIndex": 2}]
        sheet = SheetData(
            rows=rows,
            merges=merges,
            sheet_id=123,
            title="Sheet1",
            max_row=100,
            max_col=26,
        )
        assert sheet.rows == rows
        assert sheet.merges == merges
        assert sheet.sheet_id == 123
        assert sheet.title == "Sheet1"
        assert sheet.max_row == 100
        assert sheet.max_col == 26


class TestSheetClientInit:
    """Tests for SheetClient initialization."""

    def test_init_with_client(self):
        """Initialize with gspread client."""
        mock_gc = mock.MagicMock(spec=gspread.Client)
        client = SheetClient(mock_gc)
        assert client._gc is mock_gc


class TestSheetClientFromServiceAccount:
    """Tests for SheetClient.from_service_account."""

    @mock.patch("gsheet_template_renderer.sheet_client.gspread.service_account")
    def test_success(self, mock_service_account):
        """Successful service account authentication."""
        mock_gc = mock.MagicMock()
        mock_service_account.return_value = mock_gc

        client = SheetClient.from_service_account("creds.json")

        mock_service_account.assert_called_once()
        assert client._gc is mock_gc

    @mock.patch("gsheet_template_renderer.sheet_client.gspread.service_account")
    def test_failure(self, mock_service_account):
        """Failed service account authentication."""
        mock_service_account.side_effect = Exception("Auth failed")

        with pytest.raises(AuthenticationError) as exc_info:
            SheetClient.from_service_account("creds.json")

        assert "Service account authentication failed" in str(exc_info.value)


class TestSheetClientFromOAuth:
    """Tests for SheetClient.from_oauth."""

    @mock.patch("gsheet_template_renderer.sheet_client.gspread.oauth")
    def test_success(self, mock_oauth):
        """Successful OAuth authentication."""
        mock_gc = mock.MagicMock()
        mock_oauth.return_value = mock_gc

        client = SheetClient.from_oauth("creds.json", "token.json")

        mock_oauth.assert_called_once()
        assert client._gc is mock_gc

    @mock.patch("gsheet_template_renderer.sheet_client.gspread.oauth")
    def test_failure(self, mock_oauth):
        """Failed OAuth authentication."""
        mock_oauth.side_effect = Exception("OAuth failed")

        with pytest.raises(AuthenticationError) as exc_info:
            SheetClient.from_oauth("creds.json", "token.json")

        assert "OAuth authentication failed" in str(exc_info.value)


class TestSheetClientOpenSpreadsheet:
    """Tests for SheetClient.open_spreadsheet."""

    def test_success(self):
        """Successfully open a spreadsheet."""
        mock_gc = mock.MagicMock()
        mock_spreadsheet = mock.MagicMock()
        mock_gc.open_by_key.return_value = mock_spreadsheet

        client = SheetClient(mock_gc)
        result = client.open_spreadsheet("SPREADSHEET_ID")

        mock_gc.open_by_key.assert_called_once_with("SPREADSHEET_ID")
        assert result is mock_spreadsheet

    def test_not_found(self):
        """Spreadsheet not found error."""
        mock_gc = mock.MagicMock()
        mock_gc.open_by_key.side_effect = gspread.exceptions.SpreadsheetNotFound()

        client = SheetClient(mock_gc)

        with pytest.raises(SheetAPIError) as exc_info:
            client.open_spreadsheet("INVALID_ID")

        assert "Spreadsheet not found" in str(exc_info.value)
        assert exc_info.value.status_code == 404

    def test_api_error(self):
        """API error when opening spreadsheet."""
        mock_gc = mock.MagicMock()
        # Create a mock response object
        mock_response = mock.MagicMock()
        mock_response.json.return_value = {
            "error": {"code": 403, "message": "Forbidden"}
        }
        api_error = gspread.exceptions.APIError(mock_response)
        mock_gc.open_by_key.side_effect = api_error

        client = SheetClient(mock_gc)

        with pytest.raises(SheetAPIError) as exc_info:
            client.open_spreadsheet("SPREADSHEET_ID")

        assert "API error" in str(exc_info.value)

    def test_generic_error(self):
        """Generic error when opening spreadsheet."""
        mock_gc = mock.MagicMock()
        mock_gc.open_by_key.side_effect = Exception("Unknown error")

        client = SheetClient(mock_gc)

        with pytest.raises(SheetAPIError) as exc_info:
            client.open_spreadsheet("SPREADSHEET_ID")

        assert "Failed to open spreadsheet" in str(exc_info.value)


class TestSheetClientGetSheetWithFormatting:
    """Tests for SheetClient.get_sheet_with_formatting."""

    def test_success(self):
        """Successfully get sheet with formatting."""
        mock_gc = mock.MagicMock()
        mock_spreadsheet = mock.MagicMock()
        mock_gc.open_by_key.return_value = mock_spreadsheet

        mock_spreadsheet.fetch_sheet_metadata.return_value = {
            "sheets": [
                {
                    "properties": {
                        "sheetId": 123,
                        "title": "Sheet1",
                        "gridProperties": {
                            "rowCount": 100,
                            "columnCount": 26,
                        },
                    },
                    "merges": [{"sheetId": 123, "startRowIndex": 0, "endRowIndex": 2}],
                    "data": [
                        {
                            "rowData": [
                                {
                                    "values": [
                                        {"userEnteredValue": {"stringValue": "A1"}},
                                        {"userEnteredValue": {"stringValue": "B1"}},
                                    ]
                                },
                                {
                                    "values": [
                                        {"userEnteredValue": {"numberValue": 42}},
                                    ]
                                },
                            ],
                        }
                    ],
                }
            ],
        }

        client = SheetClient(mock_gc)
        sheet_data = client.get_sheet_with_formatting("SPREADSHEET_ID", "Sheet1")

        assert sheet_data.sheet_id == 123
        assert sheet_data.title == "Sheet1"
        assert sheet_data.max_row == 100
        assert sheet_data.max_col == 26
        assert len(sheet_data.rows) == 2
        assert sheet_data.rows[0][0].value == "A1"
        assert sheet_data.rows[1][0].value == 42
        assert len(sheet_data.merges) == 1

    def test_sheet_not_found(self):
        """Sheet not found in metadata."""
        mock_gc = mock.MagicMock()
        mock_spreadsheet = mock.MagicMock()
        mock_gc.open_by_key.return_value = mock_spreadsheet

        mock_spreadsheet.fetch_sheet_metadata.return_value = {"sheets": []}

        client = SheetClient(mock_gc)

        with pytest.raises(SheetAPIError) as exc_info:
            client.get_sheet_with_formatting("SPREADSHEET_ID", "NonExistent")

        assert "not found" in str(exc_info.value)
        assert exc_info.value.status_code == 404

    def test_api_error(self):
        """API error when fetching sheet data."""
        mock_gc = mock.MagicMock()
        mock_spreadsheet = mock.MagicMock()
        mock_gc.open_by_key.return_value = mock_spreadsheet

        mock_response = mock.MagicMock()
        mock_response.json.return_value = {
            "error": {"code": 500, "message": "Internal Error"}
        }
        api_error = gspread.exceptions.APIError(mock_response)
        mock_spreadsheet.fetch_sheet_metadata.side_effect = api_error

        client = SheetClient(mock_gc)

        with pytest.raises(SheetAPIError) as exc_info:
            client.get_sheet_with_formatting("SPREADSHEET_ID", "Sheet1")

        assert "API error" in str(exc_info.value)

    def test_generic_error(self):
        """Generic error when fetching sheet data."""
        mock_gc = mock.MagicMock()
        mock_spreadsheet = mock.MagicMock()
        mock_gc.open_by_key.return_value = mock_spreadsheet

        mock_spreadsheet.fetch_sheet_metadata.side_effect = Exception("Unknown")

        client = SheetClient(mock_gc)

        with pytest.raises(SheetAPIError) as exc_info:
            client.get_sheet_with_formatting("SPREADSHEET_ID", "Sheet1")

        assert "Failed to fetch sheet data" in str(exc_info.value)

    def test_empty_data_blocks(self):
        """Handle empty data blocks."""
        mock_gc = mock.MagicMock()
        mock_spreadsheet = mock.MagicMock()
        mock_gc.open_by_key.return_value = mock_spreadsheet

        mock_spreadsheet.fetch_sheet_metadata.return_value = {
            "sheets": [
                {
                    "properties": {
                        "sheetId": 123,
                        "title": "Sheet1",
                        "gridProperties": {},
                    },
                    "data": [],
                }
            ],
        }

        client = SheetClient(mock_gc)
        sheet_data = client.get_sheet_with_formatting("SPREADSHEET_ID", "Sheet1")

        assert sheet_data.rows == []

    def test_merge_filtering_by_sheet_id(self):
        """Merges are filtered by sheet ID."""
        mock_gc = mock.MagicMock()
        mock_spreadsheet = mock.MagicMock()
        mock_gc.open_by_key.return_value = mock_spreadsheet

        mock_spreadsheet.fetch_sheet_metadata.return_value = {
            "sheets": [
                {
                    "properties": {
                        "sheetId": 123,
                        "title": "Sheet1",
                    },
                    "merges": [
                        {"sheetId": 123, "startRowIndex": 0},  # This sheet
                        {"sheetId": 456, "startRowIndex": 0},  # Different sheet
                    ],
                    "data": [],
                }
            ],
        }

        client = SheetClient(mock_gc)
        sheet_data = client.get_sheet_with_formatting("SPREADSHEET_ID", "Sheet1")

        # Only merge from sheet 123 should be included
        assert len(sheet_data.merges) == 1
        assert sheet_data.merges[0]["sheetId"] == 123


class TestSheetClientBatchUpdate:
    """Tests for SheetClient.batch_update."""

    def test_empty_requests(self):
        """Empty requests returns empty dict."""
        mock_gc = mock.MagicMock()
        client = SheetClient(mock_gc)

        result = client.batch_update("SPREADSHEET_ID", [])

        assert result == {}
        mock_gc.open_by_key.assert_not_called()

    def test_success(self):
        """Successful batch update."""
        mock_gc = mock.MagicMock()
        mock_spreadsheet = mock.MagicMock()
        mock_gc.open_by_key.return_value = mock_spreadsheet
        mock_spreadsheet.batch_update.return_value = {"spreadsheetId": "ID"}

        client = SheetClient(mock_gc)
        result = client.batch_update("SPREADSHEET_ID", [{"deleteRows": {}}])

        mock_spreadsheet.batch_update.assert_called_once_with(
            {"requests": [{"deleteRows": {}}]}
        )
        assert result == {"spreadsheetId": "ID"}

    def test_api_error(self):
        """API error during batch update."""
        mock_gc = mock.MagicMock()
        mock_spreadsheet = mock.MagicMock()
        mock_gc.open_by_key.return_value = mock_spreadsheet

        mock_response = mock.MagicMock()
        mock_response.json.return_value = {
            "error": {"code": 400, "message": "Bad Request"}
        }
        api_error = gspread.exceptions.APIError(mock_response)
        mock_spreadsheet.batch_update.side_effect = api_error

        client = SheetClient(mock_gc)

        with pytest.raises(SheetAPIError) as exc_info:
            client.batch_update("SPREADSHEET_ID", [{"deleteRows": {}}])

        assert "Batch update failed" in str(exc_info.value)

    def test_generic_error(self):
        """Generic error during batch update."""
        mock_gc = mock.MagicMock()
        mock_spreadsheet = mock.MagicMock()
        mock_gc.open_by_key.return_value = mock_spreadsheet
        mock_spreadsheet.batch_update.side_effect = Exception("Unknown")

        client = SheetClient(mock_gc)

        with pytest.raises(SheetAPIError) as exc_info:
            client.batch_update("SPREADSHEET_ID", [{"deleteRows": {}}])

        assert "Failed to execute batch update" in str(exc_info.value)


class TestSheetClientGetSpreadsheetSheets:
    """Tests for SheetClient.get_spreadsheet_sheets."""

    def test_success(self):
        """Get list of sheet names."""
        mock_gc = mock.MagicMock()
        mock_spreadsheet = mock.MagicMock()
        mock_gc.open_by_key.return_value = mock_spreadsheet

        mock_ws1 = mock.MagicMock()
        mock_ws1.title = "Sheet1"
        mock_ws2 = mock.MagicMock()
        mock_ws2.title = "Sheet2"
        mock_spreadsheet.worksheets.return_value = [mock_ws1, mock_ws2]

        client = SheetClient(mock_gc)
        result = client.get_spreadsheet_sheets("SPREADSHEET_ID")

        assert result == ["Sheet1", "Sheet2"]


class TestSheetClientCopySpreadsheet:
    """Tests for SheetClient.copy_spreadsheet."""

    def test_with_title(self):
        """Copy with custom title."""
        mock_gc = mock.MagicMock()
        mock_spreadsheet = mock.MagicMock()
        mock_gc.open_by_key.return_value = mock_spreadsheet

        mock_copied = mock.MagicMock()
        mock_copied.id = "COPIED_ID"
        mock_gc.copy.return_value = mock_copied

        client = SheetClient(mock_gc)
        result = client.copy_spreadsheet("ORIGINAL_ID", "My Copy")

        mock_gc.copy.assert_called_once_with("ORIGINAL_ID", title="My Copy")
        assert result == "COPIED_ID"

    def test_without_title(self):
        """Copy without custom title uses default."""
        mock_gc = mock.MagicMock()
        mock_spreadsheet = mock.MagicMock()
        mock_spreadsheet.title = "Original"
        mock_gc.open_by_key.return_value = mock_spreadsheet

        mock_copied = mock.MagicMock()
        mock_copied.id = "COPIED_ID"
        mock_gc.copy.return_value = mock_copied

        client = SheetClient(mock_gc)
        result = client.copy_spreadsheet("ORIGINAL_ID")

        mock_gc.copy.assert_called_once_with("ORIGINAL_ID", title="Copy of Original")
        assert result == "COPIED_ID"

    def test_error(self):
        """Error during copy."""
        mock_gc = mock.MagicMock()
        mock_spreadsheet = mock.MagicMock()
        mock_gc.open_by_key.return_value = mock_spreadsheet
        mock_gc.copy.side_effect = Exception("Copy failed")

        client = SheetClient(mock_gc)

        with pytest.raises(SheetAPIError) as exc_info:
            client.copy_spreadsheet("ORIGINAL_ID")

        assert "Failed to copy spreadsheet" in str(exc_info.value)
