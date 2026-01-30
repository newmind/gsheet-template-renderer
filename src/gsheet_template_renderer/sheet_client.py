"""
Google Sheets API client wrapper.
Provides authentication and data fetching with formatting support.
"""

from dataclasses import dataclass, field
from typing import Any

import gspread
from gspread import BackOffHTTPClient

from .exceptions import AuthenticationError, SheetAPIError


@dataclass
class CellData:
    """Represents a single cell's data and formatting."""

    value: Any = None
    formatted_value: str | None = None
    format: dict | None = None
    text_format_runs: list[dict] | None = None

    @classmethod
    def from_api_response(cls, cell_data: dict) -> "CellData":
        """Create CellData from Google Sheets API response."""
        value = None
        user_entered = cell_data.get("userEnteredValue", {})
        if "stringValue" in user_entered:
            value = user_entered["stringValue"]
        elif "numberValue" in user_entered:
            value = user_entered["numberValue"]
        elif "boolValue" in user_entered:
            value = user_entered["boolValue"]
        elif "formulaValue" in user_entered:
            value = user_entered["formulaValue"]

        return cls(
            value=value,
            formatted_value=cell_data.get("formattedValue"),
            format=cell_data.get("userEnteredFormat"),
            text_format_runs=cell_data.get("textFormatRuns"),
        )


@dataclass
class SheetData:
    """Represents a worksheet's data including formatting and merges."""

    rows: list[list[CellData]] = field(default_factory=list)
    merges: list[dict] = field(default_factory=list)
    sheet_id: int = 0
    title: str = ""
    max_row: int = 0
    max_col: int = 0


class SheetClient:
    """Google Sheets API wrapper with authentication and formatting support."""

    def __init__(self, gc: gspread.Client):
        """Initialize with a gspread client instance."""
        self._gc = gc

    @classmethod
    def from_service_account(cls, credentials_path: str) -> "SheetClient":
        """
        Create SheetClient using Service Account authentication.

        Args:
            credentials_path: Path to the service account JSON file

        Returns:
            Authenticated SheetClient instance

        Raises:
            AuthenticationError: If authentication fails
        """
        try:
            gc = gspread.service_account(
                filename=credentials_path, http_client=BackOffHTTPClient
            )
            return cls(gc)
        except Exception as e:
            raise AuthenticationError(f"Service account authentication failed: {e}")

    @classmethod
    def from_oauth(
        cls,
        credentials_path: str = "credentials.json",
        token_path: str = "authorized_user.json",
    ) -> "SheetClient":
        """
        Create SheetClient using OAuth2 authentication.

        Args:
            credentials_path: Path to OAuth credentials JSON file
            token_path: Path to store/read the authorized user token

        Returns:
            Authenticated SheetClient instance

        Raises:
            AuthenticationError: If authentication fails
        """
        try:
            gc = gspread.oauth(
                credentials_filename=credentials_path,
                authorized_user_filename=token_path,
                http_client=BackOffHTTPClient,
            )
            return cls(gc)
        except Exception as e:
            raise AuthenticationError(f"OAuth authentication failed: {e}")

    def open_spreadsheet(self, spreadsheet_id: str) -> gspread.Spreadsheet:
        """
        Open a spreadsheet by ID.

        Args:
            spreadsheet_id: The spreadsheet ID from the URL

        Returns:
            gspread Spreadsheet object

        Raises:
            SheetAPIError: If the spreadsheet cannot be opened
        """
        try:
            return self._gc.open_by_key(spreadsheet_id)
        except gspread.exceptions.SpreadsheetNotFound:
            raise SheetAPIError(
                f"Spreadsheet not found: {spreadsheet_id}", status_code=404
            )
        except gspread.exceptions.APIError as e:
            raise SheetAPIError(
                f"API error opening spreadsheet: {e}",
                status_code=getattr(e, "code", None),
            )
        except Exception as e:
            raise SheetAPIError(f"Failed to open spreadsheet: {e}")

    def get_sheet_with_formatting(
        self, spreadsheet_id: str, sheet_name: str
    ) -> SheetData:
        """
        Fetch a worksheet with all cell data, formatting, and merge information.

        Args:
            spreadsheet_id: The spreadsheet ID
            sheet_name: Name of the worksheet to fetch

        Returns:
            SheetData containing all cell data with formatting

        Raises:
            SheetAPIError: If the API call fails
        """
        try:
            spreadsheet = self.open_spreadsheet(spreadsheet_id)

            # Fetch metadata with grid data
            params = {
                "includeGridData": True,
                "ranges": [sheet_name],
                "fields": ",".join(
                    [
                        "sheets.properties.sheetId",
                        "sheets.properties.title",
                        "sheets.properties.gridProperties",
                        "sheets.data.rowData.values.userEnteredValue",
                        "sheets.data.rowData.values.formattedValue",
                        "sheets.data.rowData.values.userEnteredFormat",
                        "sheets.data.rowData.values.textFormatRuns",
                        "sheets.merges",
                    ]
                ),
            }

            metadata = spreadsheet.fetch_sheet_metadata(params=params)

            if not metadata.get("sheets"):
                raise SheetAPIError(f"Sheet '{sheet_name}' not found", status_code=404)

            sheet_metadata = metadata["sheets"][0]
            properties = sheet_metadata.get("properties", {})
            grid_props = properties.get("gridProperties", {})

            sheet_data = SheetData(
                sheet_id=properties.get("sheetId", 0),
                title=properties.get("title", sheet_name),
                max_row=grid_props.get("rowCount", 0),
                max_col=grid_props.get("columnCount", 0),
            )

            # Parse merges (filter to this sheet's ID)
            all_merges = metadata.get("sheets", [{}])[0].get("merges", [])
            sheet_data.merges = [
                m for m in all_merges if m.get("sheetId", 0) == sheet_data.sheet_id
            ]

            # Parse row data
            data_blocks = sheet_metadata.get("data", [])
            if data_blocks:
                row_data = data_blocks[0].get("rowData", [])
                for row in row_data:
                    cells = []
                    for cell_data in row.get("values", []):
                        cells.append(CellData.from_api_response(cell_data))
                    sheet_data.rows.append(cells)

            return sheet_data

        except SheetAPIError:
            raise
        except gspread.exceptions.APIError as e:
            raise SheetAPIError(f"API error: {e}", status_code=getattr(e, "code", None))
        except Exception as e:
            raise SheetAPIError(f"Failed to fetch sheet data: {e}")

    def batch_update(self, spreadsheet_id: str, requests: list[dict]) -> dict:
        """
        Execute a batch update on the spreadsheet.

        Args:
            spreadsheet_id: The spreadsheet ID
            requests: List of request objects for batchUpdate

        Returns:
            API response dict

        Raises:
            SheetAPIError: If the API call fails
        """
        if not requests:
            return {}

        try:
            spreadsheet = self.open_spreadsheet(spreadsheet_id)
            return spreadsheet.batch_update({"requests": requests})
        except gspread.exceptions.APIError as e:
            raise SheetAPIError(
                f"Batch update failed: {e}", status_code=getattr(e, "code", None)
            )
        except Exception as e:
            raise SheetAPIError(f"Failed to execute batch update: {e}")

    def get_spreadsheet_sheets(self, spreadsheet_id: str) -> list[str]:
        """
        Get list of sheet names in a spreadsheet.

        Args:
            spreadsheet_id: The spreadsheet ID

        Returns:
            List of sheet names
        """
        spreadsheet = self.open_spreadsheet(spreadsheet_id)
        return [ws.title for ws in spreadsheet.worksheets()]

    def copy_spreadsheet(
        self, spreadsheet_id: str, new_title: str | None = None
    ) -> str:
        """
        Create a copy of a spreadsheet.

        Args:
            spreadsheet_id: The source spreadsheet ID
            new_title: Title for the new spreadsheet (optional)

        Returns:
            ID of the new spreadsheet
        """
        try:
            spreadsheet = self.open_spreadsheet(spreadsheet_id)
            copied = self._gc.copy(
                spreadsheet_id, title=new_title or f"Copy of {spreadsheet.title}"
            )
            return copied.id
        except Exception as e:
            raise SheetAPIError(f"Failed to copy spreadsheet: {e}")
