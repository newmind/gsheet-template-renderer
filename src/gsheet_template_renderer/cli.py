"""
Command-line interface for gsheet-template-renderer.
"""

import argparse
import json
import sys
from pathlib import Path

from . import __version__
from .renderer import render_template
from .sheet_client import SheetClient
from .exceptions import TemplateError, SheetAPIError, AuthenticationError


def parse_args(args=None):
    parser = argparse.ArgumentParser(
        prog="gsheet-render",
        description="Render Google Sheets templates with JSON data",
    )

    parser.add_argument(
        "spreadsheet_id",
        help="Google Sheets spreadsheet ID (from URL)",
    )

    parser.add_argument(
        "data",
        help="Path to the JSON data file",
    )

    parser.add_argument(
        "-c",
        "--credentials",
        metavar="FILE",
        default="credentials.json",
        help="Path to service account credentials JSON (default: credentials.json)",
    )

    parser.add_argument(
        "--oauth",
        action="store_true",
        help="Use OAuth2 authentication instead of service account",
    )

    parser.add_argument(
        "--token",
        metavar="FILE",
        default="authorized_user.json",
        help="Path to OAuth token file (default: authorized_user.json)",
    )

    parser.add_argument(
        "-s",
        "--sheets",
        nargs="+",
        metavar="SHEET",
        help="Sheet names to render (default: all sheets)",
    )

    parser.add_argument(
        "-o",
        "--output",
        metavar="SPREADSHEET_ID",
        help="Output spreadsheet ID (default: modify in-place)",
    )

    parser.add_argument(
        "--copy",
        action="store_true",
        help="Create a copy of the template before rendering (used with -o to set copy name)",
    )

    parser.add_argument(
        "-y",
        "--yes",
        action="store_true",
        help="Skip confirmation prompts",
    )

    parser.add_argument(
        "-v",
        "--version",
        action="version",
        version=f"%(prog)s {__version__}",
    )

    return parser.parse_args(args)


def main(args=None):
    parsed_args = parse_args(args)

    data_path = Path(parsed_args.data)

    if not data_path.exists():
        print(f"Error: Data file not found: {data_path}", file=sys.stderr)
        sys.exit(1)

    try:
        with open(data_path, "r", encoding="utf-8") as f:
            data = json.load(f)
    except json.JSONDecodeError as e:
        print(f"Error: JSON parsing failed: {e}", file=sys.stderr)
        sys.exit(1)

    try:
        if parsed_args.oauth:
            credentials_path = parsed_args.credentials
            if credentials_path == "credentials.json":
                credentials_path = "credentials.json"
            client = SheetClient.from_oauth(
                credentials_path=credentials_path,
                token_path=parsed_args.token,
            )
            print("Authenticated via OAuth2")
        else:
            credentials_path = Path(parsed_args.credentials)
            if not credentials_path.exists():
                print(
                    f"Error: Credentials file not found: {credentials_path}",
                    file=sys.stderr,
                )
                print(
                    "Use --oauth for OAuth2 authentication or provide -c/--credentials",
                    file=sys.stderr,
                )
                sys.exit(1)
            client = SheetClient.from_service_account(str(credentials_path))
            print("Authenticated via service account")

    except AuthenticationError as e:
        print(f"Error: Authentication failed: {e}", file=sys.stderr)
        sys.exit(1)

    try:
        target_id = parsed_args.spreadsheet_id
        output_id = parsed_args.output

        if parsed_args.copy:
            copy_title = output_id or f"Rendered copy"
            print(f"Creating copy of spreadsheet...")
            target_id = client.copy_spreadsheet(
                parsed_args.spreadsheet_id, new_title=copy_title
            )
            print(f"Created copy: https://docs.google.com/spreadsheets/d/{target_id}")
            output_id = None

        if not output_id and not parsed_args.copy and not parsed_args.yes:
            print(
                f"Warning: Spreadsheet {parsed_args.spreadsheet_id} will be modified directly."
            )
            confirm = input("Continue? [y/N]: ")
            if confirm.lower() != "y":
                print("Cancelled.")
                sys.exit(0)

        print(f"Rendering template...")
        result_id = render_template(
            client=client,
            spreadsheet_id=target_id,
            data=data,
            sheets=parsed_args.sheets,
            output_spreadsheet_id=output_id,
        )

        print(f"Done: https://docs.google.com/spreadsheets/d/{result_id}")

    except SheetAPIError as e:
        print(f"Error: API error: {e}", file=sys.stderr)
        sys.exit(1)
    except TemplateError as e:
        print(f"Error: Template rendering failed: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
