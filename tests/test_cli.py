"""Tests for cli.py - Command-line interface."""

import json
import os
import sys
import tempfile
from unittest import mock

import pytest

from gsheet_template_renderer.cli import parse_args, main
from gsheet_template_renderer.exceptions import (
    AuthenticationError,
    SheetAPIError,
    TemplateError,
)


class TestParseArgs:
    """Tests for parse_args function."""

    def test_required_args(self):
        """Required arguments: spreadsheet_id and data."""
        args = parse_args(["SPREADSHEET_ID", "data.json"])
        assert args.spreadsheet_id == "SPREADSHEET_ID"
        assert args.data == "data.json"

    def test_credentials_default(self):
        """Default credentials path."""
        args = parse_args(["ID", "data.json"])
        assert args.credentials == "credentials.json"

    def test_credentials_custom(self):
        """Custom credentials path."""
        args = parse_args(["ID", "data.json", "-c", "custom.json"])
        assert args.credentials == "custom.json"

        args = parse_args(["ID", "data.json", "--credentials", "custom.json"])
        assert args.credentials == "custom.json"

    def test_oauth_flag(self):
        """OAuth flag."""
        args = parse_args(["ID", "data.json", "--oauth"])
        assert args.oauth is True

    def test_token_default(self):
        """Default token path."""
        args = parse_args(["ID", "data.json"])
        assert args.token == "authorized_user.json"

    def test_token_custom(self):
        """Custom token path."""
        args = parse_args(["ID", "data.json", "--token", "custom_token.json"])
        assert args.token == "custom_token.json"

    def test_sheets_option(self):
        """Specific sheets to render."""
        args = parse_args(["ID", "data.json", "-s", "Sheet1", "Sheet2"])
        assert args.sheets == ["Sheet1", "Sheet2"]

        args = parse_args(["ID", "data.json", "--sheets", "Sheet1"])
        assert args.sheets == ["Sheet1"]

    def test_output_option(self):
        """Output spreadsheet ID."""
        args = parse_args(["ID", "data.json", "-o", "OUTPUT_ID"])
        assert args.output == "OUTPUT_ID"

        args = parse_args(["ID", "data.json", "--output", "OUTPUT_ID"])
        assert args.output == "OUTPUT_ID"

    def test_copy_flag(self):
        """Copy flag."""
        args = parse_args(["ID", "data.json", "--copy"])
        assert args.copy is True

    def test_yes_flag(self):
        """Yes (skip confirmation) flag."""
        args = parse_args(["ID", "data.json", "-y"])
        assert args.yes is True

        args = parse_args(["ID", "data.json", "--yes"])
        assert args.yes is True


class TestMainDataFile:
    """Tests for main function - data file handling."""

    def test_data_file_not_found(self, capsys):
        """Error when data file not found."""
        with pytest.raises(SystemExit) as exc_info:
            main(["ID", "nonexistent.json"])

        assert exc_info.value.code == 1
        captured = capsys.readouterr()
        assert "Data file not found" in captured.err

    def test_data_file_invalid_json(self, capsys):
        """Error when data file is invalid JSON."""
        with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f:
            f.write("invalid json content {")
            temp_path = f.name

        try:
            with pytest.raises(SystemExit) as exc_info:
                main(["ID", temp_path])

            assert exc_info.value.code == 1
            captured = capsys.readouterr()
            assert "JSON parsing failed" in captured.err
        finally:
            os.unlink(temp_path)


class TestMainAuthentication:
    """Tests for main function - authentication."""

    def test_service_account_credentials_not_found(self, capsys):
        """Error when service account credentials not found."""
        with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f:
            json.dump({"key": "value"}, f)
            data_path = f.name

        try:
            with pytest.raises(SystemExit) as exc_info:
                main(["ID", data_path, "-c", "nonexistent_credentials.json"])

            assert exc_info.value.code == 1
            captured = capsys.readouterr()
            assert "Credentials file not found" in captured.err
        finally:
            os.unlink(data_path)

    @mock.patch("gsheet_template_renderer.cli.SheetClient")
    def test_service_account_auth_failure(self, mock_client, capsys):
        """Error when service account authentication fails."""
        mock_client.from_service_account.side_effect = AuthenticationError(
            "Auth failed"
        )

        with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f:
            json.dump({"key": "value"}, f)
            data_path = f.name

        with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f:
            json.dump({"type": "service_account"}, f)
            creds_path = f.name

        try:
            with pytest.raises(SystemExit) as exc_info:
                main(["ID", data_path, "-c", creds_path])

            assert exc_info.value.code == 1
            captured = capsys.readouterr()
            assert "Authentication failed" in captured.err
        finally:
            os.unlink(data_path)
            os.unlink(creds_path)

    @mock.patch("gsheet_template_renderer.cli.SheetClient")
    def test_oauth_auth_failure(self, mock_client, capsys):
        """Error when OAuth authentication fails."""
        mock_client.from_oauth.side_effect = AuthenticationError("OAuth failed")

        with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f:
            json.dump({"key": "value"}, f)
            data_path = f.name

        try:
            with pytest.raises(SystemExit) as exc_info:
                main(["ID", data_path, "--oauth"])

            assert exc_info.value.code == 1
            captured = capsys.readouterr()
            assert "Authentication failed" in captured.err
        finally:
            os.unlink(data_path)

    @mock.patch("gsheet_template_renderer.cli.SheetClient")
    @mock.patch("gsheet_template_renderer.cli.render_template")
    def test_oauth_auth_success(self, mock_render, mock_client, capsys):
        """Successful OAuth authentication."""
        mock_client_instance = mock.MagicMock()
        mock_client.from_oauth.return_value = mock_client_instance
        mock_render.return_value = "OUTPUT_ID"

        with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f:
            json.dump({"key": "value"}, f)
            data_path = f.name

        try:
            main(["ID", data_path, "--oauth", "-y"])

            mock_client.from_oauth.assert_called_once()
            captured = capsys.readouterr()
            assert "OAuth2" in captured.out
        finally:
            os.unlink(data_path)


class TestMainRendering:
    """Tests for main function - rendering."""

    @mock.patch("gsheet_template_renderer.cli.SheetClient")
    @mock.patch("gsheet_template_renderer.cli.render_template")
    def test_successful_render_with_yes(self, mock_render, mock_client, capsys):
        """Successful render with -y flag (no confirmation)."""
        mock_client_instance = mock.MagicMock()
        mock_client.from_service_account.return_value = mock_client_instance
        mock_render.return_value = "OUTPUT_ID"

        with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f:
            json.dump({"key": "value"}, f)
            data_path = f.name

        with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f:
            json.dump({"type": "service_account"}, f)
            creds_path = f.name

        try:
            main(["ID", data_path, "-c", creds_path, "-y"])

            mock_render.assert_called_once()
            captured = capsys.readouterr()
            assert "Done" in captured.out
            assert "OUTPUT_ID" in captured.out
        finally:
            os.unlink(data_path)
            os.unlink(creds_path)

    @mock.patch("gsheet_template_renderer.cli.SheetClient")
    @mock.patch("gsheet_template_renderer.cli.render_template")
    def test_render_with_output_id(self, mock_render, mock_client, capsys):
        """Render with output spreadsheet ID (no confirmation needed)."""
        mock_client_instance = mock.MagicMock()
        mock_client.from_service_account.return_value = mock_client_instance
        mock_render.return_value = "NEW_OUTPUT_ID"

        with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f:
            json.dump({"key": "value"}, f)
            data_path = f.name

        with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f:
            json.dump({"type": "service_account"}, f)
            creds_path = f.name

        try:
            main(["ID", data_path, "-c", creds_path, "-o", "OUTPUT_ID"])

            call_kwargs = mock_render.call_args[1]
            assert call_kwargs["output_spreadsheet_id"] == "OUTPUT_ID"
        finally:
            os.unlink(data_path)
            os.unlink(creds_path)

    @mock.patch("gsheet_template_renderer.cli.SheetClient")
    @mock.patch("gsheet_template_renderer.cli.render_template")
    def test_render_with_copy(self, mock_render, mock_client, capsys):
        """Render with --copy flag."""
        mock_client_instance = mock.MagicMock()
        mock_client_instance.copy_spreadsheet.return_value = "COPIED_ID"
        mock_client.from_service_account.return_value = mock_client_instance
        mock_render.return_value = "COPIED_ID"

        with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f:
            json.dump({"key": "value"}, f)
            data_path = f.name

        with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f:
            json.dump({"type": "service_account"}, f)
            creds_path = f.name

        try:
            main(["ID", data_path, "-c", creds_path, "--copy"])

            mock_client_instance.copy_spreadsheet.assert_called_once()
            captured = capsys.readouterr()
            assert "Creating copy" in captured.out
        finally:
            os.unlink(data_path)
            os.unlink(creds_path)

    @mock.patch("gsheet_template_renderer.cli.SheetClient")
    @mock.patch("gsheet_template_renderer.cli.render_template")
    def test_render_with_copy_and_output_name(self, mock_render, mock_client, capsys):
        """Render with --copy and -o (output name for copy)."""
        mock_client_instance = mock.MagicMock()
        mock_client_instance.copy_spreadsheet.return_value = "COPIED_ID"
        mock_client.from_service_account.return_value = mock_client_instance
        mock_render.return_value = "COPIED_ID"

        with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f:
            json.dump({"key": "value"}, f)
            data_path = f.name

        with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f:
            json.dump({"type": "service_account"}, f)
            creds_path = f.name

        try:
            main(["ID", data_path, "-c", creds_path, "--copy", "-o", "My Copy"])

            mock_client_instance.copy_spreadsheet.assert_called_with(
                "ID", new_title="My Copy"
            )
        finally:
            os.unlink(data_path)
            os.unlink(creds_path)

    @mock.patch("gsheet_template_renderer.cli.SheetClient")
    @mock.patch("gsheet_template_renderer.cli.render_template")
    def test_render_with_sheets(self, mock_render, mock_client, capsys):
        """Render with specific sheets."""
        mock_client_instance = mock.MagicMock()
        mock_client.from_service_account.return_value = mock_client_instance
        mock_render.return_value = "ID"

        with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f:
            json.dump({"key": "value"}, f)
            data_path = f.name

        with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f:
            json.dump({"type": "service_account"}, f)
            creds_path = f.name

        try:
            main(["ID", data_path, "-c", creds_path, "-y", "-s", "Sheet1", "Sheet2"])

            call_kwargs = mock_render.call_args[1]
            assert call_kwargs["sheets"] == ["Sheet1", "Sheet2"]
        finally:
            os.unlink(data_path)
            os.unlink(creds_path)

    @mock.patch("gsheet_template_renderer.cli.SheetClient")
    @mock.patch("builtins.input", return_value="n")
    def test_render_cancelled_by_user(self, mock_input, mock_client, capsys):
        """Render cancelled when user says no."""
        mock_client_instance = mock.MagicMock()
        mock_client.from_service_account.return_value = mock_client_instance

        with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f:
            json.dump({"key": "value"}, f)
            data_path = f.name

        with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f:
            json.dump({"type": "service_account"}, f)
            creds_path = f.name

        try:
            with pytest.raises(SystemExit) as exc_info:
                main(["ID", data_path, "-c", creds_path])

            assert exc_info.value.code == 0
            captured = capsys.readouterr()
            assert "Cancelled" in captured.out
        finally:
            os.unlink(data_path)
            os.unlink(creds_path)

    @mock.patch("gsheet_template_renderer.cli.SheetClient")
    @mock.patch("gsheet_template_renderer.cli.render_template")
    @mock.patch("builtins.input", return_value="y")
    def test_render_confirmed_by_user(
        self, mock_input, mock_render, mock_client, capsys
    ):
        """Render proceeds when user confirms."""
        mock_client_instance = mock.MagicMock()
        mock_client.from_service_account.return_value = mock_client_instance
        mock_render.return_value = "ID"

        with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f:
            json.dump({"key": "value"}, f)
            data_path = f.name

        with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f:
            json.dump({"type": "service_account"}, f)
            creds_path = f.name

        try:
            main(["ID", data_path, "-c", creds_path])

            mock_render.assert_called_once()
        finally:
            os.unlink(data_path)
            os.unlink(creds_path)


class TestMainErrors:
    """Tests for main function - error handling."""

    @mock.patch("gsheet_template_renderer.cli.SheetClient")
    @mock.patch("gsheet_template_renderer.cli.render_template")
    def test_sheet_api_error(self, mock_render, mock_client, capsys):
        """SheetAPIError is handled."""
        mock_client_instance = mock.MagicMock()
        mock_client.from_service_account.return_value = mock_client_instance
        mock_render.side_effect = SheetAPIError("API error")

        with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f:
            json.dump({"key": "value"}, f)
            data_path = f.name

        with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f:
            json.dump({"type": "service_account"}, f)
            creds_path = f.name

        try:
            with pytest.raises(SystemExit) as exc_info:
                main(["ID", data_path, "-c", creds_path, "-y"])

            assert exc_info.value.code == 1
            captured = capsys.readouterr()
            assert "API error" in captured.err
        finally:
            os.unlink(data_path)
            os.unlink(creds_path)

    @mock.patch("gsheet_template_renderer.cli.SheetClient")
    @mock.patch("gsheet_template_renderer.cli.render_template")
    def test_template_error(self, mock_render, mock_client, capsys):
        """TemplateError is handled."""
        mock_client_instance = mock.MagicMock()
        mock_client.from_service_account.return_value = mock_client_instance
        mock_render.side_effect = TemplateError("Template error")

        with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f:
            json.dump({"key": "value"}, f)
            data_path = f.name

        with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f:
            json.dump({"type": "service_account"}, f)
            creds_path = f.name

        try:
            with pytest.raises(SystemExit) as exc_info:
                main(["ID", data_path, "-c", creds_path, "-y"])

            assert exc_info.value.code == 1
            captured = capsys.readouterr()
            assert "Template rendering failed" in captured.err
        finally:
            os.unlink(data_path)
            os.unlink(creds_path)
