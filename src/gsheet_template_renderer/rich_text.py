"""
Rich Text processor for Google Sheets templates.
Handles variable substitution while preserving textFormatRuns formatting.
"""

import re
from typing import Any

from .parser import VARIABLE_PATTERN
from .expressions import evaluate_expression


class RichTextProcessor:
    """Processes Rich Text content with variable substitution and index recalculation."""

    def process(
        self, content: str, runs: list[dict] | None, context: dict[str, Any]
    ) -> tuple[str, list[dict] | None]:
        """
        Process Rich Text content with variable substitution.

        Substitutes {{ variable }} placeholders while recalculating
        textFormatRuns indices to preserve formatting.

        Args:
            content: Original text with {{ variable }} placeholders
            runs: Original textFormatRuns list (can be None for plain text)
            context: Data context for variable evaluation

        Returns:
            Tuple of (new_text, new_runs)
            - new_text: Text after variable substitution
            - new_runs: Adjusted textFormatRuns with recalculated indices, or None
        """
        if not content:
            return content, runs

        # Find all variable matches with their positions
        substitutions = self._find_substitutions(content, context)

        if not substitutions:
            # No variables to substitute
            return content, runs

        # Apply substitutions and get new text
        new_text = self._apply_substitutions(content, substitutions)

        if runs is None:
            return new_text, None

        # Recalculate run indices
        new_runs = self._recalculate_indices(content, substitutions, runs)

        # Filter out invalid runs (those with startIndex beyond text length)
        new_runs = [r for r in new_runs if r.get("startIndex", 0) < len(new_text)]

        return new_text, new_runs if new_runs else None

    def _find_substitutions(
        self, content: str, context: dict[str, Any]
    ) -> list[tuple[int, int, str, str]]:
        """
        Find all variable substitutions to make.

        Returns:
            List of (start, end, original, replacement) tuples sorted by position
        """
        substitutions = []

        for match in VARIABLE_PATTERN.finditer(content):
            expr = match.group(1).strip()
            start = match.start()
            end = match.end()
            original = match.group(0)

            # Evaluate the expression
            value = evaluate_expression(expr, context)

            if value is not None:
                replacement = str(value)
                substitutions.append((start, end, original, replacement))

        return substitutions

    def _apply_substitutions(
        self, content: str, substitutions: list[tuple[int, int, str, str]]
    ) -> str:
        """Apply substitutions to content, processing from end to start."""
        result = content

        # Process from end to start to preserve positions
        for start, end, original, replacement in reversed(substitutions):
            result = result[:start] + replacement + result[end:]

        return result

    def _recalculate_indices(
        self,
        original_content: str,
        substitutions: list[tuple[int, int, str, str]],
        runs: list[dict],
    ) -> list[dict]:
        """
        Recalculate run indices after substitutions.

        The algorithm:
        1. For each run, track its original startIndex
        2. For each substitution (processed left to right):
           - Calculate the delta (replacement_len - original_len)
           - If run starts after substitution end: shift by delta
           - If run starts within substitution: keep at substitution start
           - If run starts before substitution: no change for this substitution
        """
        if not runs:
            return []

        # Create mutable copies of runs
        new_runs = []
        for run in runs:
            new_run = dict(run)
            if "format" in run:
                new_run["format"] = dict(run["format"])
            new_runs.append(new_run)

        # Track cumulative offset
        cumulative_delta = 0

        # Process substitutions left to right
        for sub_start, sub_end, original, replacement in substitutions:
            original_len = sub_end - sub_start
            replacement_len = len(replacement)
            delta = replacement_len - original_len

            for run in new_runs:
                run_start = run.get("startIndex", 0)

                # Adjust for previous substitutions
                adjusted_sub_start = sub_start + cumulative_delta
                adjusted_sub_end = sub_end + cumulative_delta

                if run_start >= adjusted_sub_end:
                    # Run starts after substitution - shift by delta
                    run["startIndex"] = run_start + delta
                elif run_start > adjusted_sub_start:
                    # Run starts within the substitution - move to substitution start
                    run["startIndex"] = adjusted_sub_start
                # else: run starts before substitution - no change

            cumulative_delta += delta

        # Sort runs by startIndex and remove duplicates at same position
        new_runs.sort(key=lambda r: r.get("startIndex", 0))

        # Remove runs with negative indices
        new_runs = [r for r in new_runs if r.get("startIndex", 0) >= 0]

        return new_runs

    def process_plain_text(self, content: str, context: dict[str, Any]) -> str:
        """
        Process plain text (no Rich Text formatting) with variable substitution.

        Args:
            content: Text with {{ variable }} placeholders
            context: Data context for variable evaluation

        Returns:
            Text after variable substitution
        """
        new_text, _ = self.process(content, None, context)
        return new_text
