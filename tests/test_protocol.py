"""Tests for protocol parser."""

import pytest
from nagiostatus.protocol import LQLParser, ProtocolError, Query


class TestLQLParser:
    """Test LQL parser."""

    def setup_method(self):
        """Setup test."""
        self.parser = LQLParser()

    def test_parse_simple_get(self):
        """Test parsing simple GET query."""
        query = self.parser.parse("GET hosts")
        assert query.command == 'GET'
        assert query.table == 'hosts'

    def test_parse_get_with_columns(self):
        """Test GET with columns."""
        query_text = """GET hosts
Columns: name state address"""
        query = self.parser.parse(query_text)
        assert query.command == 'GET'
        assert query.table == 'hosts'
        assert query.columns == ['name', 'state', 'address']

    def test_parse_get_with_filter(self):
        """Test GET with filter."""
        query_text = """GET hosts
Filter: state = 1"""
        query = self.parser.parse(query_text)
        assert query.command == 'GET'
        assert len(query.filters) == 1
        assert query.filters[0]['column'] == 'state'
        assert query.filters[0]['operator'] == 'eq'
        assert query.filters[0]['value'] == '1'

    def test_parse_multiple_filters(self):
        """Test multiple filters."""
        query_text = """GET services
Filter: state = 2
Filter: acknowledged = 0"""
        query = self.parser.parse(query_text)
        assert len(query.filters) == 2

    def test_parse_output_format(self):
        """Test output format."""
        query_text = """GET hosts
OutputFormat: json"""
        query = self.parser.parse(query_text)
        assert query.output_format == 'json'

    def test_parse_limit(self):
        """Test limit."""
        query_text = """GET hosts
Limit: 10"""
        query = self.parser.parse(query_text)
        assert query.limit == 10

    def test_parse_offset(self):
        """Test offset."""
        query_text = """GET hosts
Offset: 5"""
        query = self.parser.parse(query_text)
        assert query.offset == 5

    def test_parse_sort(self):
        """Test sorting."""
        query_text = """GET hosts
Sort: name asc"""
        query = self.parser.parse(query_text)
        assert len(query.sort) == 1
        assert query.sort[0]['column'] == 'name'
        assert query.sort[0]['direction'] == 'asc'

    def test_parse_stats(self):
        """Test statistics."""
        query_text = """GET services
Stats: state = 0
Stats: state = 1"""
        query = self.parser.parse(query_text)
        assert len(query.stats) == 2

    def test_parse_command(self):
        """Test COMMAND parsing."""
        query_text = "COMMAND [1234567890] ACKNOWLEDGE_HOST_PROBLEM;host1;2;1;1;admin;test"
        query = self.parser.parse(query_text)
        assert query.command == 'COMMAND'
        assert query.command_text == "[1234567890] ACKNOWLEDGE_HOST_PROBLEM;host1;2;1;1;admin;test"

    def test_parse_empty_query(self):
        """Test empty query raises error."""
        with pytest.raises(ProtocolError):
            self.parser.parse("")

    def test_parse_invalid_command(self):
        """Test invalid command raises error."""
        with pytest.raises(ProtocolError):
            self.parser.parse("INVALID hosts")

    def test_filter_operators(self):
        """Test different filter operators."""
        test_cases = [
            ("Filter: state = 1", 'eq'),
            ("Filter: state != 1", 'ne'),
            ("Filter: state < 1", 'lt'),
            ("Filter: state > 1", 'gt'),
            ("Filter: state <= 1", 'lte'),
            ("Filter: state >= 1", 'gte'),
            ("Filter: name ~ test", 'regex'),
            ("Filter: name !~ test", 'not_regex'),
        ]

        for filter_line, expected_op in test_cases:
            query = self.parser.parse(f"GET hosts\n{filter_line}")
            assert query.filters[0]['operator'] == expected_op

    def test_complex_query(self):
        """Test complex query with multiple features."""
        query_text = """GET services
Columns: host_name description state plugin_output
Filter: state = 2
Filter: acknowledged = 0
Sort: host_name asc
Limit: 50
OutputFormat: json"""
        query = self.parser.parse(query_text)

        assert query.command == 'GET'
        assert query.table == 'services'
        assert len(query.columns) == 4
        assert len(query.filters) == 2
        assert len(query.sort) == 1
        assert query.limit == 50
        assert query.output_format == 'json'
