"""
Main renderer for Google Sheets templates.
Processes template files and outputs rendered sheets with styles preserved.
"""

from dataclasses import dataclass, field
from typing import Any

from .sheet_client import SheetClient, SheetData, CellData
from .batch_builder import BatchBuilder
from .rich_text import RichTextProcessor
from .parser import (
    parse_cell,
    is_control_statement,
    extract_variables,
    substitute_variables,
    evaluate_condition,
    Token,
    TokenType,
)
from .expressions import evaluate_expression, resolve_path
from .exceptions import TemplateSyntaxError, TemplateRenderError


@dataclass
class RenderContext:
    """Context for rendering operations, providing access to sheets across the spreadsheet."""

    client: SheetClient | None = None
    spreadsheet_id: str = ""
    sheet_cache: dict[str, list[list[dict]]] = field(default_factory=dict)

    def get_sheet_rows(
        self, sheet_name: str
    ) -> tuple[list[list[dict]] | None, str | None]:
        """
        Get rows data for a sheet, using cache if available.

        Returns:
            Tuple of (rows_data, error_message). If successful, error_message is None.
        """
        if sheet_name in self.sheet_cache:
            return self.sheet_cache[sheet_name], None

        if self.client is None or not self.spreadsheet_id:
            return None, "RenderContext not properly initialized"

        try:
            sheet_data = self.client.get_sheet_with_formatting(
                self.spreadsheet_id, sheet_name
            )
            rows_data = _convert_to_rows_data(sheet_data)
            self.sheet_cache[sheet_name] = rows_data
            return rows_data, None
        except Exception as e:
            return None, f"Sheet '{sheet_name}' not found: {e}"


class LoopContext:
    """
    Provides loop metadata for {% for %} loops.

    Attributes:
        index: 1-based iteration count
        index0: 0-based iteration count
        first: True if first iteration
        last: True if last iteration
        length: Total number of items
    """

    def __init__(self, index0: int, length: int):
        self.index = index0 + 1
        self.index0 = index0
        self.first = index0 == 0
        self.last = index0 == length - 1
        self.length = length

    def __repr__(self):
        return f"LoopContext(index={self.index}, first={self.first}, last={self.last}, length={self.length})"


def render_template(
    client: SheetClient,
    spreadsheet_id: str,
    data: dict[str, Any],
    sheets: list[str] | None = None,
    output_spreadsheet_id: str | None = None,
) -> str:
    """
    Render a Google Sheets template.

    Args:
        client: Authenticated SheetClient instance
        spreadsheet_id: Template spreadsheet ID
        data: Dictionary containing the data to render
        sheets: Optional list of sheet names to process. If None, all sheets are processed.
        output_spreadsheet_id: Optional output spreadsheet ID. If None, renders in-place.

    Returns:
        The spreadsheet ID that was rendered (useful when creating a copy)

    Raises:
        TemplateRenderError: If rendering fails
        SheetAPIError: If API calls fail
    """
    # Determine target spreadsheet
    target_id = output_spreadsheet_id or spreadsheet_id

    # If output_spreadsheet_id is different, we assume it already exists
    # (caller should copy the spreadsheet first if needed)

    # Get list of sheets to process
    if sheets is None:
        target_sheets = client.get_spreadsheet_sheets(target_id)
    else:
        available_sheets = client.get_spreadsheet_sheets(target_id)
        target_sheets = [s for s in sheets if s in available_sheets]

    # Process each sheet
    for sheet_name in target_sheets:
        _render_sheet(client, target_id, sheet_name, data)

    return target_id


def _render_sheet(
    client: SheetClient,
    spreadsheet_id: str,
    sheet_name: str,
    data: dict[str, Any],
) -> None:
    """
    Render a single worksheet.

    Strategy:
    1. Fetch sheet data with formatting
    2. Parse rows and process control structures
    3. Build batch update requests
    4. Execute batch update
    """
    sheet_data = client.get_sheet_with_formatting(spreadsheet_id, sheet_name)

    if not sheet_data.rows:
        return

    rows_data = _convert_to_rows_data(sheet_data)
    merges_by_row = _collect_merge_info(sheet_data)

    render_ctx = RenderContext(
        client=client,
        spreadsheet_id=spreadsheet_id,
        sheet_cache={sheet_name: rows_data},
    )

    output_rows, output_merges = _process_rows(
        rows_data, data, render_ctx, merges_by_row
    )

    # Build batch update requests
    builder = BatchBuilder()

    # First, clear existing merges
    for merge in sheet_data.merges:
        builder.add_unmerge(
            sheet_data.sheet_id,
            merge.get("startRowIndex", 0),
            merge.get("endRowIndex", 1),
            merge.get("startColumnIndex", 0),
            merge.get("endColumnIndex", 1),
        )

    # Calculate row changes
    original_row_count = len(sheet_data.rows)
    output_row_count = len(output_rows)

    # Delete extra rows if output is shorter
    if output_row_count < original_row_count:
        builder.add_delete_rows(
            sheet_data.sheet_id, output_row_count, original_row_count
        )
    # Insert rows if output is longer
    elif output_row_count > original_row_count:
        builder.add_insert_rows(
            sheet_data.sheet_id,
            original_row_count,
            output_row_count - original_row_count,
        )

    # Update cell values and formatting
    if output_rows:
        cell_updates = _build_cell_updates(output_rows)
        builder.add_update_cells(
            sheet_data.sheet_id,
            start_row=0,
            start_col=0,
            rows_data=cell_updates,
        )

    # Apply output merges
    for merge in output_merges:
        builder.add_merge(
            sheet_data.sheet_id,
            merge["start_row"],
            merge["end_row"] + 1,  # API expects exclusive end
            merge["start_col"],
            merge["end_col"] + 1,  # API expects exclusive end
        )

    # Execute batch update
    if builder:
        requests = builder.build()["requests"]
        client.batch_update(spreadsheet_id, requests)


def _convert_to_rows_data(sheet_data: SheetData) -> list[list[dict]]:
    """Convert SheetData rows to internal row format."""
    rows_data = []

    for row in sheet_data.rows:
        row_cells = []
        for cell in row:
            row_cells.append(
                {
                    "value": cell.value,
                    "format": cell.format,
                    "text_format_runs": cell.text_format_runs,
                    "formatted_value": cell.formatted_value,
                }
            )
        rows_data.append(row_cells)

    return rows_data


def _collect_merge_info(sheet_data: SheetData) -> dict[int, list[dict]]:
    """
    Collect merge information from sheet data.

    Returns:
        Dictionary mapping row index (0-based) to list of merges starting at that row.
    """
    merges_by_row: dict[int, list[dict]] = {}

    for merge in sheet_data.merges:
        min_row = merge.get("startRowIndex", 0)
        max_row = merge.get("endRowIndex", 1) - 1  # API uses exclusive end
        min_col = merge.get("startColumnIndex", 0)
        max_col = merge.get("endColumnIndex", 1) - 1  # API uses exclusive end

        merge_info = {
            "min_col": min_col,
            "max_col": max_col,
            "row_span": max_row - min_row + 1,
        }

        if min_row not in merges_by_row:
            merges_by_row[min_row] = []
        merges_by_row[min_row].append(merge_info)

    return merges_by_row


def _process_rows(
    rows_data: list[list[dict]],
    context: dict[str, Any],
    render_ctx: RenderContext | None = None,
    merges_by_row: dict[int, list[dict]] | None = None,
) -> tuple[list[list[dict]], list[dict]]:
    """
    Process template rows and return output rows with merge information.

    Handles for loops, if statements, set, include_section, and variable substitution.
    """
    if merges_by_row is None:
        merges_by_row = {}
    if render_ctx is None:
        render_ctx = RenderContext()

    output_rows = []
    output_merges = []
    row_idx = 0

    while row_idx < len(rows_data):
        row = rows_data[row_idx]
        first_cell_value = row[0]["value"] if row else None

        # Check if this is a control statement row
        if first_cell_value and is_control_statement(str(first_cell_value)):
            token = parse_cell(str(first_cell_value))

            if token is None:
                # Unknown control statement, skip the row
                row_idx += 1
                continue

            if token.type == TokenType.COMMENT:
                # Skip comment rows
                row_idx += 1
                continue

            elif token.type == TokenType.DEFINE_SECTION:
                # Skip define_section markers
                row_idx += 1
                continue

            elif token.type == TokenType.ENDDEFINE_SECTION:
                # Skip enddefine_section markers
                row_idx += 1
                continue

            elif token.type == TokenType.INCLUDE_SECTION:
                if token.include_sheet_is_var:
                    sheet_name = resolve_path(context, token.include_sheet)
                    if sheet_name is None:
                        output_rows.append(row)
                        error_row = _create_error_row(
                            f"[ERROR] Variable '{token.include_sheet}' not found",
                            len(row),
                        )
                        output_rows.append(error_row)
                        row_idx += 1
                        continue
                    sheet_name = str(sheet_name)
                else:
                    sheet_name = token.include_sheet

                section_rows, error_msg = _get_section_rows(
                    render_ctx, sheet_name, token.section_name
                )

                if error_msg:
                    output_rows.append(row)
                    error_row = _create_error_row(f"[ERROR] {error_msg}", len(row))
                    output_rows.append(error_row)
                else:
                    processed_rows, processed_merges = _process_rows(
                        section_rows, context, render_ctx, {}
                    )
                    current_output_start = len(output_rows)
                    for merge in processed_merges:
                        output_merges.append(
                            {
                                "start_row": current_output_start + merge["start_row"],
                                "end_row": current_output_start + merge["end_row"],
                                "start_col": merge["start_col"],
                                "end_col": merge["end_col"],
                            }
                        )
                    output_rows.extend(processed_rows)

                row_idx += 1
                continue

            elif token.type == TokenType.FOR_START:
                # Process for loop
                end_idx = _find_matching_end(
                    rows_data, row_idx, TokenType.FOR_START, TokenType.FOR_END
                )
                if end_idx is None:
                    raise TemplateSyntaxError(
                        f"Missing {{% endfor %}} for loop starting", row=row_idx + 1
                    )

                # Get the iterable
                iterable = resolve_path(context, token.loop_iter)
                if iterable is None:
                    iterable = []

                # Convert to list to get length
                iterable_list = (
                    list(iterable)
                    if not isinstance(iterable, (list, tuple))
                    else iterable
                )
                iterable_length = len(iterable_list)

                # Process loop body for each item
                body_rows = rows_data[row_idx + 1 : end_idx]
                body_start_idx = row_idx + 1

                # Extract merges for loop body
                body_merges = _extract_body_merges(
                    merges_by_row, body_start_idx, end_idx
                )

                for idx, item in enumerate(iterable_list):
                    # Create loop context object
                    loop_obj = LoopContext(idx, iterable_length)
                    # Create new context with loop variable and loop object
                    loop_context = {**context, token.loop_var: item, "loop": loop_obj}
                    # Recursively process body rows
                    processed_rows, processed_merges = _process_rows(
                        body_rows, loop_context, render_ctx, body_merges
                    )

                    # Offset processed merges to current output position
                    current_output_start = len(output_rows)
                    for merge in processed_merges:
                        output_merges.append(
                            {
                                "start_row": current_output_start + merge["start_row"],
                                "end_row": current_output_start + merge["end_row"],
                                "start_col": merge["start_col"],
                                "end_col": merge["end_col"],
                            }
                        )
                    output_rows.extend(processed_rows)

                # Skip to after endfor
                row_idx = end_idx + 1
                continue

            elif token.type == TokenType.SET:
                # Process set statement
                value = evaluate_expression(token.set_value, context)
                context[token.set_var] = value
                row_idx += 1
                continue

            elif token.type == TokenType.IF_START:
                # Process if statement
                end_idx, branches = _find_if_branches(rows_data, row_idx)
                if end_idx is None:
                    raise TemplateSyntaxError(
                        f"Missing {{% endif %}} for if starting", row=row_idx + 1
                    )

                # Evaluate branches in order
                executed = False
                for branch_type, condition, start, end in branches:
                    if branch_type == "if" or branch_type == "elif":
                        if evaluate_condition(condition, context):
                            body_rows = rows_data[start:end]
                            body_merges = _extract_body_merges(
                                merges_by_row, start, end
                            )
                            processed_rows, processed_merges = _process_rows(
                                body_rows, context, render_ctx, body_merges
                            )
                            # Offset merges
                            current_output_start = len(output_rows)
                            for merge in processed_merges:
                                output_merges.append(
                                    {
                                        "start_row": current_output_start
                                        + merge["start_row"],
                                        "end_row": current_output_start
                                        + merge["end_row"],
                                        "start_col": merge["start_col"],
                                        "end_col": merge["end_col"],
                                    }
                                )
                            output_rows.extend(processed_rows)
                            executed = True
                            break
                    elif branch_type == "else":
                        if not executed:
                            body_rows = rows_data[start:end]
                            body_merges = _extract_body_merges(
                                merges_by_row, start, end
                            )
                            processed_rows, processed_merges = _process_rows(
                                body_rows, context, render_ctx, body_merges
                            )
                            # Offset merges
                            current_output_start = len(output_rows)
                            for merge in processed_merges:
                                output_merges.append(
                                    {
                                        "start_row": current_output_start
                                        + merge["start_row"],
                                        "end_row": current_output_start
                                        + merge["end_row"],
                                        "start_col": merge["start_col"],
                                        "end_col": merge["end_col"],
                                    }
                                )
                            output_rows.extend(processed_rows)
                        break

                # Skip to after endif
                row_idx = end_idx + 1
                continue

            elif token.type in (
                TokenType.FOR_END,
                TokenType.IF_END,
                TokenType.ELIF,
                TokenType.ELSE,
            ):
                # These should be handled by their parent constructs
                row_idx += 1
                continue

        # Regular row - process variables and add to output
        current_output_row = len(output_rows)
        processed_row = _process_row_variables(row, context)
        output_rows.append(processed_row)

        # Add merges starting at this row
        if row_idx in merges_by_row:
            for merge in merges_by_row[row_idx]:
                output_merges.append(
                    {
                        "start_row": current_output_row,
                        "end_row": current_output_row + merge["row_span"] - 1,
                        "start_col": merge["min_col"],
                        "end_col": merge["max_col"],
                    }
                )

        row_idx += 1

    return output_rows, output_merges


def _extract_body_merges(
    merges_by_row: dict[int, list[dict]],
    body_start: int,
    body_end: int,
) -> dict[int, list[dict]]:
    result: dict[int, list[dict]] = {}

    for row_idx, merges in merges_by_row.items():
        if body_start <= row_idx < body_end:
            relative_idx = row_idx - body_start
            result[relative_idx] = merges

    return result


def _get_section_rows(
    render_ctx: RenderContext,
    sheet_name: str,
    section_name: str,
) -> tuple[list[list[dict]], str | None]:
    """
    Get rows from a defined section in another sheet.

    Returns:
        Tuple of (rows_data, error_message). If successful, error_message is None.
    """
    sheet_rows, error = render_ctx.get_sheet_rows(sheet_name)

    if error:
        return [], f"Sheet '{sheet_name}': {error}"

    if sheet_rows is None:
        return [], f"Sheet '{sheet_name}' not found"

    section_rows, error = _find_section_in_rows(sheet_rows, section_name)

    if error:
        return [], f"{error} (sheet: {sheet_name})"

    return section_rows, None


def _find_section_in_rows(
    rows_data: list[list[dict]],
    section_name: str,
) -> tuple[list[list[dict]], str | None]:
    """Find a defined section in rows and return its content."""
    start_idx = None
    end_idx = None

    for row_idx, row in enumerate(rows_data):
        if not row:
            continue

        cell_value = row[0].get("value")
        if cell_value is None:
            continue

        token = parse_cell(str(cell_value))
        if token is None:
            continue

        if token.type == TokenType.DEFINE_SECTION:
            if token.section_name == section_name and start_idx is None:
                start_idx = row_idx

        elif token.type == TokenType.ENDDEFINE_SECTION:
            if start_idx is not None:
                end_idx = row_idx
                break

    if start_idx is None:
        return [], f"Section '{section_name}': define_section marker not found"

    if end_idx is None:
        return [], f"Section '{section_name}': enddefine_section marker not found"

    return rows_data[start_idx + 1 : end_idx], None


def _process_row_variables(row: list[dict], context: dict[str, Any]) -> list[dict]:
    """Process variable substitutions in a row."""
    result = []
    rich_text_processor = RichTextProcessor()

    for cell_data in row:
        value = cell_data.get("value")
        cell_format = cell_data.get("format")
        text_format_runs = cell_data.get("text_format_runs")
        new_value = value
        new_runs = text_format_runs

        if value is not None:
            str_value = str(value)

            # Check if this cell has Rich Text
            if text_format_runs:
                # Process Rich Text with index recalculation
                new_value, new_runs = rich_text_processor.process(
                    str_value, text_format_runs, context
                )
            else:
                # Plain text variable substitution
                variables = extract_variables(str_value)

                if variables:
                    # Build replacements dict
                    replacements = {}
                    for expr in variables:
                        evaluated = evaluate_expression(expr, context)
                        if evaluated is not None:
                            replacements[expr] = evaluated

                    # Substitute variables
                    new_value = substitute_variables(str_value, replacements)

                    # If the entire cell was a single variable, preserve the type
                    if str_value.strip().startswith(
                        "{{"
                    ) and str_value.strip().endswith("}}"):
                        single_expr = variables[0] if len(variables) == 1 else None
                        if single_expr and single_expr in replacements:
                            new_value = replacements[single_expr]

        result.append(
            {
                "value": new_value,
                "format": cell_format,
                "text_format_runs": new_runs,
            }
        )

    return result


def _build_cell_updates(output_rows: list[list[dict]]) -> list[list[dict]]:
    """Build cell update data for batch request."""
    cell_updates = []

    for row in output_rows:
        row_cells = []
        for cell_data in row:
            value = cell_data.get("value")
            cell_format = cell_data.get("format")
            text_format_runs = cell_data.get("text_format_runs")

            cell_update: dict = {}

            # Set value
            if value is None:
                cell_update["userEnteredValue"] = {}
            elif isinstance(value, bool):
                cell_update["userEnteredValue"] = {"boolValue": value}
            elif isinstance(value, (int, float)):
                cell_update["userEnteredValue"] = {"numberValue": value}
            elif isinstance(value, str) and value.startswith("="):
                cell_update["userEnteredValue"] = {"formulaValue": value}
            else:
                cell_update["userEnteredValue"] = {"stringValue": str(value)}

            # Set format
            if cell_format:
                cell_update["userEnteredFormat"] = cell_format

            # Set Rich Text runs
            if text_format_runs:
                cell_update["textFormatRuns"] = text_format_runs

            row_cells.append(cell_update)
        cell_updates.append(row_cells)

    return cell_updates


def _find_matching_end(
    rows_data: list[list[dict]],
    start_idx: int,
    start_type: TokenType,
    end_type: TokenType,
) -> int | None:
    """Find the matching end tag for a control structure."""
    depth = 0

    for idx in range(start_idx, len(rows_data)):
        row = rows_data[idx]
        first_cell_value = row[0]["value"] if row else None

        if first_cell_value and is_control_statement(str(first_cell_value)):
            token = parse_cell(str(first_cell_value))
            if token:
                if token.type == start_type:
                    depth += 1
                elif token.type == end_type:
                    depth -= 1
                    if depth == 0:
                        return idx

    return None


def _find_if_branches(
    rows_data: list[list[dict]],
    start_idx: int,
) -> tuple[int | None, list[tuple[str, str, int, int]]]:
    """
    Find all branches of an if statement.

    Returns:
        (endif_idx, [(branch_type, condition, body_start, body_end), ...])
    """
    branches = []
    depth = 0
    current_branch_start = start_idx + 1
    current_branch_type = "if"
    current_condition = ""

    # Get the initial if condition
    first_row = rows_data[start_idx]
    if first_row:
        token = parse_cell(str(first_row[0]["value"]))
        if token and token.type == TokenType.IF_START:
            current_condition = token.expression

    for idx in range(start_idx, len(rows_data)):
        row = rows_data[idx]
        first_cell_value = row[0]["value"] if row else None

        if first_cell_value and is_control_statement(str(first_cell_value)):
            token = parse_cell(str(first_cell_value))
            if token:
                if token.type == TokenType.IF_START:
                    if idx == start_idx:
                        depth = 1
                    else:
                        depth += 1

                elif token.type == TokenType.ELIF and depth == 1:
                    # End current branch, start elif branch
                    branches.append(
                        (
                            current_branch_type,
                            current_condition,
                            current_branch_start,
                            idx,
                        )
                    )
                    current_branch_type = "elif"
                    current_condition = token.expression
                    current_branch_start = idx + 1

                elif token.type == TokenType.ELSE and depth == 1:
                    # End current branch, start else branch
                    branches.append(
                        (
                            current_branch_type,
                            current_condition,
                            current_branch_start,
                            idx,
                        )
                    )
                    current_branch_type = "else"
                    current_condition = ""
                    current_branch_start = idx + 1

                elif token.type == TokenType.IF_END:
                    depth -= 1
                    if depth == 0:
                        # End the last branch
                        branches.append(
                            (
                                current_branch_type,
                                current_condition,
                                current_branch_start,
                                idx,
                            )
                        )
                        return idx, branches

    return None, branches


def _create_error_row(error_msg: str, num_cols: int) -> list[dict]:
    """
    Create a row with an error message styled in red bold.
    """
    error_format = {
        "textFormat": {
            "foregroundColor": {"red": 1.0, "green": 0.0, "blue": 0.0},
            "bold": True,
        }
    }

    row = []
    for col_idx in range(num_cols):
        if col_idx == 0:
            row.append(
                {
                    "value": error_msg,
                    "format": error_format,
                    "text_format_runs": None,
                }
            )
        else:
            row.append(
                {
                    "value": None,
                    "format": None,
                    "text_format_runs": None,
                }
            )

    return row
