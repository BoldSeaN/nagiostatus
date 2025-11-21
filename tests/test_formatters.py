"""Tests for output formatters."""

import json
import pytest
from nagiostatus.formatters import (
    CSVFormatter,
    JSONFormatter,
    WrappedJSONFormatter,
    PythonFormatter,
    get_formatter,
    format_response,
    format_error,
)


class TestCSVFormatter:
    """Test CSV formatter."""

    def test_format_empty_data(self):
        """Test formatting empty data."""
        formatter = CSVFormatter()
        result = formatter.format([])
        assert result == ""

    def test_format_simple_data(self):
        """Test formatting simple data."""
        formatter = CSVFormatter()
        data = [
            {'name': 'host1', 'state': 0},
            {'name': 'host2', 'state': 1},
        ]
        result = formatter.format(data, columns=['name', 'state'])
        lines = result.split('\n')
        assert len(lines) == 2
        assert lines[0] == 'host1;0'
        assert lines[1] == 'host2;1'

    def test_format_missing_column(self):
        """Test formatting with missing column."""
        formatter = CSVFormatter()
        data = [{'name': 'host1'}]
        result = formatter.format(data, columns=['name', 'state'])
        assert result == 'host1;'


class TestJSONFormatter:
    """Test JSON formatter."""

    def test_format_empty_data(self):
        """Test formatting empty data."""
        formatter = JSONFormatter()
        result = formatter.format([])
        assert result == "[]"

    def test_format_simple_data(self):
        """Test formatting simple data."""
        formatter = JSONFormatter()
        data = [
            {'name': 'host1', 'state': 0},
            {'name': 'host2', 'state': 1},
        ]
        result = formatter.format(data, columns=['name', 'state'])
        parsed = json.loads(result)
        assert len(parsed) == 2
        assert parsed[0] == ['host1', 0]
        assert parsed[1] == ['host2', 1]

    def test_format_full_dict(self):
        """Test formatting without column selection."""
        formatter = JSONFormatter()
        data = [{'name': 'host1', 'state': 0}]
        result = formatter.format(data)
        parsed = json.loads(result)
        assert parsed == [{'name': 'host1', 'state': 0}]


class TestWrappedJSONFormatter:
    """Test wrapped JSON formatter."""

    def test_format_empty_data(self):
        """Test formatting empty data."""
        formatter = WrappedJSONFormatter()
        result = formatter.format([])
        parsed = json.loads(result)
        assert parsed['columns'] == []
        assert parsed['data'] == []
        assert parsed['total_count'] == 0

    def test_format_simple_data(self):
        """Test formatting simple data."""
        formatter = WrappedJSONFormatter()
        data = [
            {'name': 'host1', 'state': 0},
            {'name': 'host2', 'state': 1},
        ]
        result = formatter.format(data, columns=['name', 'state'])
        parsed = json.loads(result)
        assert parsed['columns'] == ['name', 'state']
        assert len(parsed['data']) == 2
        assert parsed['data'][0] == ['host1', 0]
        assert parsed['total_count'] == 2


class TestPythonFormatter:
    """Test Python formatter."""

    def test_format_simple_data(self):
        """Test formatting simple data."""
        formatter = PythonFormatter()
        data = [
            {'name': 'host1', 'state': 0},
        ]
        result = formatter.format(data, columns=['name', 'state'])
        # Should be Python literal
        assert result == "[['host1', 0]]"


class TestGetFormatter:
    """Test get_formatter function."""

    def test_get_csv_formatter(self):
        """Test getting CSV formatter."""
        formatter = get_formatter('csv')
        assert isinstance(formatter, CSVFormatter)

    def test_get_json_formatter(self):
        """Test getting JSON formatter."""
        formatter = get_formatter('json')
        assert isinstance(formatter, JSONFormatter)

    def test_get_wrapped_json_formatter(self):
        """Test getting wrapped JSON formatter."""
        formatter = get_formatter('wrapped_json')
        assert isinstance(formatter, WrappedJSONFormatter)

    def test_get_python_formatter(self):
        """Test getting Python formatter."""
        formatter = get_formatter('python')
        assert isinstance(formatter, PythonFormatter)

    def test_get_unknown_formatter(self):
        """Test getting unknown formatter raises error."""
        with pytest.raises(ValueError):
            get_formatter('unknown')


class TestFormatResponse:
    """Test format_response function."""

    def test_format_with_fixed16_header(self):
        """Test formatting with fixed16 header."""
        data = [{'name': 'host1'}]
        result = format_response(
            data,
            columns=['name'],
            output_format='json',
            response_header='fixed16'
        )

        # Should have header
        result_str = result.decode('utf-8')
        lines = result_str.split('\n', 1)
        assert len(lines) == 2

        # Parse header
        header = lines[0]
        parts = header.split()
        assert len(parts) == 2
        assert parts[0] == '200'  # Status code

    def test_format_without_header(self):
        """Test formatting without header."""
        data = [{'name': 'host1'}]
        result = format_response(
            data,
            columns=['name'],
            output_format='json',
            response_header='off'
        )

        # Should not have header
        result_str = result.decode('utf-8')
        assert result_str.startswith('[')


class TestFormatError:
    """Test format_error function."""

    def test_format_error_with_header(self):
        """Test formatting error with header."""
        result = format_error(
            "Test error",
            error_code=400,
            response_header='fixed16'
        )

        result_str = result.decode('utf-8')
        lines = result_str.split('\n', 1)
        header = lines[0]
        parts = header.split()
        assert parts[0] == '400'

    def test_format_error_without_header(self):
        """Test formatting error without header."""
        result = format_error(
            "Test error",
            error_code=400,
            response_header='off'
        )

        result_str = result.decode('utf-8')
        assert result_str == "Test error"
