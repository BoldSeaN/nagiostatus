"""Output formatters for Livestatus responses."""

import json
from typing import List, Dict, Any, Optional


class OutputFormatter:
    """Base class for output formatters."""

    def format(self, data: List[Dict[str, Any]], columns: Optional[List[str]] = None) -> str:
        """
        Format data for output.

        Args:
            data: List of dictionaries containing row data
            columns: List of column names (if None, use keys from first row)

        Returns:
            Formatted output string
        """
        raise NotImplementedError


class CSVFormatter(OutputFormatter):
    """CSV output formatter (semicolon-separated)."""

    def format(self, data: List[Dict[str, Any]], columns: Optional[List[str]] = None) -> str:
        """Format data as CSV with semicolon separators."""
        if not data:
            return ""

        # Determine columns
        if columns is None:
            columns = list(data[0].keys()) if data else []

        # Build output
        lines = []
        for row in data:
            values = []
            for col in columns:
                value = row.get(col, '')
                # Convert to string and escape
                value_str = str(value) if value is not None else ''
                values.append(value_str)
            lines.append(';'.join(values))

        return '\n'.join(lines)


class JSONFormatter(OutputFormatter):
    """JSON output formatter."""

    def format(self, data: List[Dict[str, Any]], columns: Optional[List[str]] = None) -> str:
        """Format data as JSON array."""
        if columns is None:
            # Return full dictionaries
            return json.dumps(data, separators=(',', ':'))

        # Return only requested columns as arrays
        result = []
        for row in data:
            row_data = [row.get(col) for col in columns]
            result.append(row_data)

        return json.dumps(result, separators=(',', ':'))


class WrappedJSONFormatter(OutputFormatter):
    """Wrapped JSON output formatter."""

    def format(self, data: List[Dict[str, Any]], columns: Optional[List[str]] = None) -> str:
        """
        Format data as wrapped JSON object.

        Returns object with 'columns', 'data', and 'total_count' fields.
        """
        if columns is None:
            columns = list(data[0].keys()) if data else []

        # Build data arrays
        data_arrays = []
        for row in data:
            row_data = [row.get(col) for col in columns]
            data_arrays.append(row_data)

        result = {
            'columns': columns,
            'data': data_arrays,
            'total_count': len(data_arrays)
        }

        return json.dumps(result, separators=(',', ':'))


class PythonFormatter(OutputFormatter):
    """Python literal output formatter."""

    def format(self, data: List[Dict[str, Any]], columns: Optional[List[str]] = None) -> str:
        """Format data as Python list literal."""
        if columns is None:
            # Return full dictionaries
            return repr(data)

        # Return only requested columns as arrays
        result = []
        for row in data:
            row_data = [row.get(col) for col in columns]
            result.append(row_data)

        return repr(result)


def get_formatter(output_format: str) -> OutputFormatter:
    """
    Get formatter instance for specified format.

    Args:
        output_format: Format name (csv, json, wrapped_json, python, python3)

    Returns:
        OutputFormatter instance

    Raises:
        ValueError: If format is unknown
    """
    formatters = {
        'csv': CSVFormatter,
        'json': JSONFormatter,
        'wrapped_json': WrappedJSONFormatter,
        'python': PythonFormatter,
        'python3': PythonFormatter,
    }

    formatter_class = formatters.get(output_format.lower())
    if not formatter_class:
        raise ValueError(f"Unknown output format: {output_format}")

    return formatter_class()


def format_response(data: List[Dict[str, Any]],
                   columns: Optional[List[str]] = None,
                   output_format: str = 'csv',
                   response_header: str = 'fixed16') -> bytes:
    """
    Format response with optional header.

    Args:
        data: Data to format
        columns: Columns to include
        output_format: Output format name
        response_header: Response header format ('off' or 'fixed16')

    Returns:
        Formatted response as bytes
    """
    formatter = get_formatter(output_format)
    body = formatter.format(data, columns)

    # Add response header if requested
    if response_header == 'fixed16':
        # Fixed16 format: 3-digit status code + space + 11-digit length + newline + data
        # Status codes: 200 = OK, 400 = Bad request, 404 = Table not found, etc.
        status = 200
        body_bytes = body.encode('utf-8')
        length = len(body_bytes)
        header = f"{status:3d} {length:11d}\n"
        return header.encode('utf-8') + body_bytes
    else:
        # No header
        return body.encode('utf-8')


def format_error(error_message: str,
                error_code: int = 400,
                response_header: str = 'fixed16') -> bytes:
    """
    Format error response.

    Args:
        error_message: Error message
        error_code: HTTP-style error code (400, 404, 500, etc.)
        response_header: Response header format

    Returns:
        Formatted error response as bytes
    """
    if response_header == 'fixed16':
        body_bytes = error_message.encode('utf-8')
        length = len(body_bytes)
        header = f"{error_code:3d} {length:11d}\n"
        return header.encode('utf-8') + body_bytes
    else:
        return error_message.encode('utf-8')
